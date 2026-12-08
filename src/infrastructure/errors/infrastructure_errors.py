from __future__ import annotations
from dataclasses import dataclass
from typing import Any

@dataclass(eq=False)
class InfrastructureError(Exception):
    message: str
    code: str = "INFRASTRUCTURE_ERROR"
    details: dict[str, Any] | None = None

    def __str__(self) -> str:
        return self.message


class ExternalServiceError(InfrastructureError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message=message, code="EXTERNAL_SERVICE_ERROR", details=details)


class InfrastructureTimeoutError(InfrastructureError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message=message, code="INFRA_TIMEOUT", details=details)
