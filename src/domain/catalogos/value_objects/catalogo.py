from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class CodigoEnteroCatalogo:
    valor: int

    def __post_init__(self) -> None:
        if not isinstance(self.valor, int) or self.valor <= 0:
            raise DomainValidationError("El codigo entero del catalogo debe ser mayor a cero.")

    def __int__(self) -> int:
        return self.valor


@dataclass(frozen=True)
class CodigoTarifaCatalogo(CodigoEnteroCatalogo):
    """El codigo de una tarifa de IVA: el 0 es el IVA 0 % del SRI y es valido (los demas codigos son mayores a cero)."""

    def __post_init__(self) -> None:
        if not isinstance(self.valor, int) or isinstance(self.valor, bool) or self.valor < 0:
            raise DomainValidationError("El codigo de la tarifa debe ser un entero mayor o igual a cero.")


@dataclass(frozen=True)
class CodigoTextoCatalogo:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DomainValidationError("El codigo de texto del catalogo es obligatorio.")
        object.__setattr__(self, "valor", self.valor.strip())

    def __str__(self) -> str:
        return self.valor


@dataclass(frozen=True)
class TextoCatalogo:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DomainValidationError("El texto del catalogo es obligatorio.")
        object.__setattr__(self, "valor", self.valor.strip())

    def __str__(self) -> str:
        return self.valor


@dataclass(frozen=True)
class PorcentajeCatalogo:
    valor: float

    def __post_init__(self) -> None:
        if not isinstance(self.valor, (int, float)):
            raise DomainValidationError("El porcentaje debe ser numerico.")
        normalizado = float(self.valor)
        if normalizado < 0 or normalizado > 100:
            raise DomainValidationError("El porcentaje debe estar entre 0 y 100.")
        object.__setattr__(self, "valor", normalizado)

    def __float__(self) -> float:
        return self.valor

