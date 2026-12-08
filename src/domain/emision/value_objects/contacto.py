from __future__ import annotations

from dataclasses import dataclass
import re

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class CorreoElectronico:
    valor: str

    _PATRON = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self._PATRON.match(self.valor.strip()):
            raise DomainValidationError("Correo electronico invalido.")


@dataclass(frozen=True)
class EstadoSri:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DomainValidationError("Estado SRI obligatorio.")
        if len(self.valor.strip()) > 200:
            raise DomainValidationError("Estado SRI invalido. Maximo 200 caracteres.")
