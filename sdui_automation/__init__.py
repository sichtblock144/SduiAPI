"""Automation helpers for running Sdui exports inside Docker."""

from .client import SduiClient, AuthenticationError, SduiAPIError
from .config import AutomationConfig
from .exporters import AbsenceExportResult, CourseExportResult

__all__ = [
    "SduiClient",
    "AuthenticationError",
    "SduiAPIError",
    "AutomationConfig",
    "AbsenceExportResult",
    "CourseExportResult",
]
