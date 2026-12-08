from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class AsuntoCorreo:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DomainValidationError("Asunto del correo obligatorio.")
        if len(self.valor.strip()) > 300:
            raise DomainValidationError("Asunto del correo invalido. Maximo 300 caracteres.")


@dataclass(frozen=True)
class CuerpoCorreo:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DomainValidationError("Cuerpo del correo obligatorio.")
