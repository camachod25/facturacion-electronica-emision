from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(eq=False)
class ApplicationError(Exception):
    """Error base de capa aplicación (use cases, DTOs, orquestación)."""

    message: str
    code: str = "APPLICATION_ERROR"
    details: dict[str, Any] | None = None

    def __str__(self) -> str:
        return self.message


class ApplicationValidationError(ApplicationError):
    """Error de validación de entrada en aplicación (no reglas de dominio)."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            code="APPLICATION_VALIDATION_ERROR",
            details=details,
        )


class UseCaseExecutionError(ApplicationError):
    """Error al ejecutar un caso de uso por estado/proceso inválido."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            code="USE_CASE_EXECUTION_ERROR",
            details=details,
        )


class DependencyNotConfiguredError(ApplicationError):
    """Falta una dependencia requerida por el caso de uso."""

    def __init__(self, dependency: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=f"Dependencia no configurada: {dependency}.",
            code="DEPENDENCY_NOT_CONFIGURED",
            details={"dependency": dependency, **(details or {})},
        )
