"""Configuration helpers for the automation CLI."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


DEFAULT_BASE_URL = "https://api.sdui.app/v1"
DEFAULT_LOGIN_ENDPOINT = "/auth/login"
DEFAULT_COURSES_ENDPOINT = "/courses"
DEFAULT_ABSENCES_ENDPOINT = "/absences"


@dataclass(slots=True)
class AutomationConfig:
    """Runtime configuration for the automation CLI."""

    username: str
    password: str
    school: Optional[str]
    output_dir: Path
    base_url: str = DEFAULT_BASE_URL
    login_endpoint: str = DEFAULT_LOGIN_ENDPOINT
    courses_endpoint: str = DEFAULT_COURSES_ENDPOINT
    absences_endpoint: str = DEFAULT_ABSENCES_ENDPOINT
    verify_ssl: bool = True

    @classmethod
    def from_environment(cls) -> "AutomationConfig":
        """Build a configuration instance from environment variables.

        Required variables:
            ``SDUI_USERNAME`` and ``SDUI_PASSWORD``

        Optional variables:
            ``SDUI_SCHOOL`` – identifier of the school/tenant if required by the API
            ``SDUI_BASE_URL`` – base API URL (default ``https://api.sdui.app/v1``)
            ``SDUI_LOGIN_ENDPOINT`` – relative path for the login endpoint (default ``/auth/login``)
            ``SDUI_COURSES_ENDPOINT`` – relative path returning the course overview
            ``SDUI_ABSENCES_ENDPOINT`` – relative path returning the absences listing
            ``SDUI_OUTPUT_DIR`` – directory to store the exports (default ``/output``)
            ``SDUI_VERIFY_SSL`` – set to ``0`` or ``false`` to disable TLS verification
        """

        username = os.environ.get("SDUI_USERNAME")
        password = os.environ.get("SDUI_PASSWORD")

        if not username or not password:
            raise ValueError(
                "SDUI_USERNAME and SDUI_PASSWORD must be provided via environment variables."
            )

        school = os.environ.get("SDUI_SCHOOL") or None
        base_url = os.environ.get("SDUI_BASE_URL", DEFAULT_BASE_URL)
        login_endpoint = os.environ.get("SDUI_LOGIN_ENDPOINT", DEFAULT_LOGIN_ENDPOINT)
        courses_endpoint = os.environ.get("SDUI_COURSES_ENDPOINT", DEFAULT_COURSES_ENDPOINT)
        absences_endpoint = os.environ.get("SDUI_ABSENCES_ENDPOINT", DEFAULT_ABSENCES_ENDPOINT)

        output_dir = Path(os.environ.get("SDUI_OUTPUT_DIR", "/output"))
        verify_ssl = os.environ.get("SDUI_VERIFY_SSL", "1").lower() not in {"0", "false", "no"}

        return cls(
            username=username,
            password=password,
            school=school,
            output_dir=output_dir,
            base_url=base_url.rstrip("/"),
            login_endpoint=_normalise_endpoint(login_endpoint),
            courses_endpoint=_normalise_endpoint(courses_endpoint),
            absences_endpoint=_normalise_endpoint(absences_endpoint),
            verify_ssl=verify_ssl,
        )


def _normalise_endpoint(endpoint: str) -> str:
    endpoint = endpoint.strip()
    if not endpoint.startswith("/"):
        endpoint = f"/{endpoint}"
    return endpoint
