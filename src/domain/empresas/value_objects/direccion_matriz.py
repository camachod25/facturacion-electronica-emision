from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class DireccionMatrizEmpresa:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DomainValidationError("direccion_matriz es obligatoria.")
        valor = self.valor.strip()
        if len(valor) > 350:
            raise DomainValidationError("direccion_matriz excede la longitud maxima de 350.")
        object.__setattr__(self, "valor", valor)

    def __str__(self) -> str:
        return self.valor
