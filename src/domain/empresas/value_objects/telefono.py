from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class TelefonoEmpresa:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DomainValidationError("telefono invalido.")
        valor = self.valor.strip()
        if len(valor) > 15:
            raise DomainValidationError("telefono excede la longitud maxima de 15.")
        object.__setattr__(self, "valor", valor)

    def __str__(self) -> str:
        return self.valor
