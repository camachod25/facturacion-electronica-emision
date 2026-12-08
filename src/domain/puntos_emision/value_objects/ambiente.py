from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class AmbientePuntoEmision:
    valor: int

    def __post_init__(self) -> None:
        if not isinstance(self.valor, int) or self.valor <= 0:
            raise DomainValidationError("ambiente debe ser entero mayor a cero.")
