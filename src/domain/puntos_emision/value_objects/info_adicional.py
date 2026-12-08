from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class InfoAdicionalPuntoEmision:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DomainValidationError("info_adicional invalida.")
        object.__setattr__(self, "valor", self.valor.strip())

    def __str__(self) -> str:
        return self.valor
