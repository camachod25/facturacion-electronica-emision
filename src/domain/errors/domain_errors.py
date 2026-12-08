from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(eq=False)
class DomainError(Exception):
    """Error base de dominio."""

    message: str
    code: str = "DOMAIN_ERROR"
    details: dict[str, Any] | None = None

    def __str__(self) -> str:
        return self.message


class DomainValidationError(DomainError):
    """Error de validacion de reglas de dominio."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message=message, code="DOMAIN_VALIDATION_ERROR", details=details)


class BusinessRuleViolationError(DomainError):
    """Error cuando se viola una regla de negocio."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message=message, code="BUSINESS_RULE_VIOLATION", details=details)


class EntityNotFoundError(DomainError):
    """Error cuando una entidad no existe."""

    def __init__(self, entity: str, identifier: Any) -> None:
        super().__init__(
            message=f"{entity} no encontrado.",
            code="ENTITY_NOT_FOUND",
            details={"entity": entity, "identifier": identifier},
        )


class DuplicateEntityError(DomainError):
    """Error cuando se intenta crear una entidad duplicada."""

    def __init__(self, entity: str, identifier: Any) -> None:
        super().__init__(
            message=f"{entity} ya existe.",
            code="DUPLICATE_ENTITY",
            details={"entity": entity, "identifier": identifier},
        )

class DocumentoNotFoundError(EntityNotFoundError):
    def __init__(self, identifier: Any) -> None:
        super().__init__(entity="Documento", identifier=identifier)


class DocumentoDuplicadoError(DuplicateEntityError):
    def __init__(self, identifier: Any) -> None:
        super().__init__(entity="Documento", identifier=identifier)

class FileNotFoundError(EntityNotFoundError):
    def __init__(self, identifier: Any) -> None:
        super().__init__(entity = "File", identifier=identifier)

__all__ = [
    "DomainError",
    "DomainValidationError",
    "BusinessRuleViolationError",
    "EntityNotFoundError",
    "DuplicateEntityError",
    "DocumentoNotFoundError",
    "DocumentoDuplicadoError",
    "FileNotFoundError"
]


