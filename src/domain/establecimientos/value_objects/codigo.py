from __future__ import annotations

from dataclasses import dataclass
import re

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class CodigoEstablecimiento:
    valor: str

    _PATRON = re.compile(r"^\d{3}$")

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self._PATRON.match(self.valor.strip()):
            raise DomainValidationError("establecimiento invalido. Debe tener 3 digitos.")
        object.__setattr__(self, "valor", self.valor.strip())

    def __str__(self) -> str:
        return self.valor
