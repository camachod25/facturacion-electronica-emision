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
class NombreDestinatario:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DomainValidationError("Nombre del destinatario obligatorio.")
        if len(self.valor.strip()) > 300:
            raise DomainValidationError("Nombre del destinatario invalido. Maximo 300 caracteres.")
