from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class ContribuyenteEspecialEmpresa:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DomainValidationError("contribuyente_especial invalido.")
        valor = self.valor.strip()
        if len(valor) > 13:
            raise DomainValidationError("contribuyente_especial excede la longitud maxima de 13.")
        object.__setattr__(self, "valor", valor)

    def __str__(self) -> str:
        return self.valor


@dataclass(frozen=True)
class AgenteRetencionEmpresa:
    valor: int

    def __post_init__(self) -> None:
        if not isinstance(self.valor, int) or self.valor <= 0:
            raise DomainValidationError("agente_retencion debe ser entero mayor a cero.")
