from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class SecuencialPuntoEmision:
    valor: int
    def __post_init__(self) -> None:
        if not isinstance(self.valor, int) or self.valor < 0:
            raise DomainValidationError("El secuencial debe ser entero mayor o igual a cero.")
