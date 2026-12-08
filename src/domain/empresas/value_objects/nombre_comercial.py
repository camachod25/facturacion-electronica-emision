from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class NombreComercialEmpresa:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DomainValidationError("nombre_comercial invalido.")
        valor = self.valor.strip()
        if len(valor) > 300:
            raise DomainValidationError("nombre_comercial excede la longitud maxima de 300.")
        object.__setattr__(self, "valor", valor)

    def __str__(self) -> str:
        return self.valor
