"""HTTP client for interacting with the Sdui API."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, Iterable, Optional

import requests

logger = logging.getLogger(__name__)


class SduiAPIError(RuntimeError):
    """Raised when the Sdui API returns an unexpected response."""


class AuthenticationError(SduiAPIError):
    """Raised when authentication fails."""


@dataclass(slots=True)
class TokenBundle:
    access_token: str
    refresh_token: Optional[str] = None


class SduiClient:
    """Simple wrapper around ``requests`` with token handling."""

    def __init__(
        self,
        base_url: str,
        login_endpoint: str,
        courses_endpoint: str,
        absences_endpoint: str,
        verify_ssl: bool = True,
        session: Optional[requests.Session] = None,
        timeout: float = 30.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.login_endpoint = self._normalise(login_endpoint)
        self.courses_endpoint = self._normalise(courses_endpoint)
        self.absences_endpoint = self._normalise(absences_endpoint)
        self.verify_ssl = verify_ssl
        self.session = session or requests.Session()
        self.session.headers.setdefault("Accept", "application/json")
        self.timeout = timeout
        self._token_bundle: Optional[TokenBundle] = None

    def authenticate(self, username: str, password: str, school: Optional[str] = None) -> None:
        payload: Dict[str, Any] = {"username": username, "password": password}
        if school:
            payload["school"] = school

        response = self.session.post(
            self._make_url(self.login_endpoint),
            json=payload,
            timeout=self.timeout,
            verify=self.verify_ssl,
        )
        if response.status_code >= 400:
            logger.error("Authentication failed with status %s: %s", response.status_code, response.text)
            raise AuthenticationError("Login failed – check your credentials or school identifier.")

        token_bundle = self._parse_token_response(response.json())
        self._apply_token(token_bundle)

    def fetch_courses(self) -> Dict[str, Any]:
        return self._get_json(self.courses_endpoint)

    def fetch_absences(self) -> Dict[str, Any]:
        return self._get_json(self.absences_endpoint)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_json(self, endpoint: str) -> Dict[str, Any]:
        if not self._token_bundle:
            raise AuthenticationError("Client is not authenticated. Call authenticate() first.")

        response = self.session.get(
            self._make_url(endpoint),
            timeout=self.timeout,
            verify=self.verify_ssl,
        )
        if response.status_code >= 400:
            logger.error("GET %s failed with status %s: %s", endpoint, response.status_code, response.text)
            raise SduiAPIError(f"Request to {endpoint} failed with status {response.status_code}.")

        try:
            return response.json()
        except ValueError as exc:
            raise SduiAPIError("Failed to decode JSON response from the Sdui API.") from exc

    def _apply_token(self, bundle: TokenBundle) -> None:
        self._token_bundle = bundle
        self.session.headers.update({"Authorization": f"Bearer {bundle.access_token}"})

    def _parse_token_response(self, payload: Dict[str, Any]) -> TokenBundle:
        logger.debug("Token response payload: %s", payload)
        tokens = self._extract_first(payload, [
            ("data", "access_token"),
            ("data", "accessToken"),
            ("data", "token"),
            ("access_token",),
            ("accessToken",),
            ("token",),
        ])
        refresh = self._extract_first(payload, [
            ("data", "refresh_token"),
            ("data", "refreshToken"),
            ("refresh_token",),
            ("refreshToken",),
        ])

        if not tokens:
            raise AuthenticationError("Could not locate an access token in the authentication response.")

        return TokenBundle(access_token=tokens, refresh_token=refresh)

    def _extract_first(self, payload: Dict[str, Any], paths: Iterable[Iterable[str]]) -> Optional[str]:
        for path in paths:
            value: Any = payload
            for key in path:
                if isinstance(value, dict) and key in value:
                    value = value[key]
                else:
                    break
            else:
                if isinstance(value, str) and value:
                    return value
        return None

    def _make_url(self, endpoint: str) -> str:
        return f"{self.base_url}{endpoint}"

    @staticmethod
    def _normalise(endpoint: str) -> str:
        endpoint = endpoint.strip()
        if not endpoint.startswith("/"):
            endpoint = f"/{endpoint}"
        return endpoint
