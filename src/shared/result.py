from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Generic, TypeVar

from src.domain.errors.domain_errors import DomainError
from src.infrastructure.errors.infrastructure_errors import InfrastructureError
from src.application.errors.application_erros import ApplicationError

T = TypeVar("T")


@dataclass(frozen=True)
class ErrorInfo:
    """Representa un error normalizado entre capas."""

    layer: str
    code: str
    message: str
    details: dict[str, Any] | None = None


@dataclass(frozen=True)
class Result(Generic[T]):
    """Contenedor de éxito/error para casos de uso y adaptadores."""

    is_success: bool
    value: T | None = None
    error: ErrorInfo | None = None

    @classmethod
    def ok(cls, value: T | None = None) -> "Result[T]":
        return cls(is_success=True, value=value, error=None)

    @classmethod
    def fail(cls, error: ErrorInfo) -> "Result[T]":
        return cls(is_success=False, value=None, error=error)

    @classmethod
    def from_exception(cls, exc: Exception) -> "Result[T]":
        return cls.fail(error=error_from_exception(exc))

    @property
    def is_failure(self) -> bool:
        return not self.is_success

    def unwrap(self) -> T:
        if self.is_failure:
            message = self.error.message if self.error else "Error desconocido."
            raise RuntimeError(message)
        return self.value  # type: ignore[return-value]


def error_from_exception(exc: Exception) -> ErrorInfo:
    """Mapea excepciones a una estructura de error por capa."""
    if isinstance(exc, DomainError):
        return ErrorInfo(
            layer="domain",
            code=exc.code,
            message=exc.message,
            details=exc.details,
        )

    if isinstance(exc, ApplicationError):
        return ErrorInfo(
            layer="application",
            code="APPLICATION_VALIDATION_ERROR",
            message=str(exc),
        )

    if isinstance(exc, InfrastructureError):
        return ErrorInfo(
            layer="infrastructure",
            code=exc.code,
            message=exc.message,
            details=exc.details,
        )

    return ErrorInfo(
        layer="infrastructure",
        code="UNEXPECTED_ERROR",
        message=str(exc) or "Error inesperado.",
    )
