from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class MontoNoNegativo:
    valor: float

    def __post_init__(self) -> None:
        if not isinstance(self.valor, (int, float)):
            raise DomainValidationError("Monto invalido. Debe ser numerico.")
        if self.valor < 0:
            raise DomainValidationError("Monto invalido. No puede ser negativo.")


@dataclass(frozen=True)
class CantidadPositiva:
    valor: float

    def __post_init__(self) -> None:
        if not isinstance(self.valor, (int, float)):
            raise DomainValidationError("Cantidad invalida. Debe ser numerica.")
        if self.valor <= 0:
            raise DomainValidationError("Cantidad invalida. Debe ser mayor a cero.")


@dataclass(frozen=True)
class TarifaNoNegativa:
    valor: float

    def __post_init__(self) -> None:
        if not isinstance(self.valor, (int, float)):
            raise DomainValidationError("Tarifa invalida. Debe ser numerica.")
        if self.valor < 0:
            raise DomainValidationError("Tarifa invalida. No puede ser negativa.")


@dataclass(frozen=True)
class PorcentajeRetencion:
    valor: float

    def __post_init__(self) -> None:
        if not isinstance(self.valor, (int, float)):
            raise DomainValidationError("Porcentaje de retencion invalido. Debe ser numerico.")
        if self.valor < 0 or self.valor > 100:
            raise DomainValidationError("Porcentaje de retencion invalido. Debe estar entre 0 y 100.")
