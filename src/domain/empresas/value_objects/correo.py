from __future__ import annotations

from dataclasses import dataclass
import re

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class CorreoEmpresa:
    valor: str

    _PATRON = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self._PATRON.match(self.valor.strip()):
            raise DomainValidationError("correo invalido.")
        valor = self.valor.strip()
        if len(valor) > 200:
            raise DomainValidationError("correo excede la longitud maxima de 200.")
        object.__setattr__(self, "valor", valor)

    def __str__(self) -> str:
        return self.valor
