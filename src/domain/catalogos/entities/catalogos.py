from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.domain.catalogos.value_objects.catalogo import (
    CodigoEnteroCatalogo,
    CodigoTextoCatalogo,
    PorcentajeCatalogo,
    TextoCatalogo,
)
from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class CatAmbiente:
    codigo: CodigoEnteroCatalogo
    nombre: TextoCatalogo


@dataclass(frozen=True)
class CatCodigoSustento:
    codigo: CodigoTextoCatalogo
    tipo: TextoCatalogo
    cod_tipo_comprobante: list[Any] | dict[str, Any]

    def __post_init__(self) -> None:
        _validar_json_catalogo(self.cod_tipo_comprobante, "cod_tipo_comprobante")


@dataclass(frozen=True)
class CatDocumentoSustento:
    codigo: CodigoEnteroCatalogo
    tipo: TextoCatalogo
    transaccion: list[Any] | dict[str, Any] | None = None
    sustento: list[Any] | dict[str, Any] | None = None

    def __post_init__(self) -> None:
        if self.transaccion is not None:
            _validar_json_catalogo(self.transaccion, "transaccion")
        if self.sustento is not None:
            _validar_json_catalogo(self.sustento, "sustento")


@dataclass(frozen=True)
class CatFormaPago:
    codigo: CodigoTextoCatalogo
    nombre: TextoCatalogo


@dataclass(frozen=True)
class CatImpuesto:
    codigo: CodigoEnteroCatalogo
    impuesto: TextoCatalogo


@dataclass(frozen=True)
class CatImpuestoRetencion:
    codigo: CodigoEnteroCatalogo
    descripcion: TextoCatalogo


@dataclass(frozen=True)
class CatRetencionIsd:
    codigo: CodigoEnteroCatalogo
    porcentaje: PorcentajeCatalogo
    descripcion: TextoCatalogo


@dataclass(frozen=True)
class CatRetencionIva:
    codigo: CodigoEnteroCatalogo
    porcentaje: PorcentajeCatalogo
    descripcion: TextoCatalogo


@dataclass(frozen=True)
class CatRetencionIvaPreRenta:
    codigo: CodigoEnteroCatalogo
    porcentaje: PorcentajeCatalogo
    descripcion: TextoCatalogo
    tarifa: float | None = None

    def __post_init__(self) -> None:
        if self.tarifa is not None and not isinstance(self.tarifa, (int, float)):
            raise DomainValidationError("La tarifa debe ser numerica.")


@dataclass(frozen=True)
class CatRetencionRenta:
    id: int | None
    descripcion: TextoCatalogo
    porcentaje_desde: PorcentajeCatalogo
    porcentaje_hasta: PorcentajeCatalogo
    codigo: CodigoTextoCatalogo

    def __post_init__(self) -> None:
        if self.id is not None and (not isinstance(self.id, int) or self.id <= 0):
            raise DomainValidationError("El id de cat_retencion_renta debe ser mayor a cero.")
        if self.porcentaje_desde.valor > self.porcentaje_hasta.valor:
            raise DomainValidationError(
                "porcentaje_desde no puede ser mayor que porcentaje_hasta."
            )


@dataclass(frozen=True)
class CatTarifaIce:
    codigo: CodigoEnteroCatalogo
    descripcion: TextoCatalogo
    tarifa_advalorem: float | None = None
    tarifa_especifica: float | None = None

    def __post_init__(self) -> None:
        _validar_numero_opcional(self.tarifa_advalorem, "tarifa_advalorem")
        _validar_numero_opcional(self.tarifa_especifica, "tarifa_especifica")


@dataclass(frozen=True)
class CatTarifaIva:
    codigo: CodigoEnteroCatalogo
    porcentaje: PorcentajeCatalogo
    descripcion: TextoCatalogo


@dataclass(frozen=True)
class CatTipoComprobante:
    codigo: CodigoTextoCatalogo
    nombre: TextoCatalogo
    cod_portal_sri: int | None = None

    def __post_init__(self) -> None:
        if self.cod_portal_sri is not None and (
            not isinstance(self.cod_portal_sri, int) or self.cod_portal_sri <= 0
        ):
            raise DomainValidationError("cod_portal_sri debe ser entero mayor a cero.")


@dataclass(frozen=True)
class CatTipoEmision:
    codigo: CodigoEnteroCatalogo
    descripcion: TextoCatalogo


@dataclass(frozen=True)
class CatTipoIdentificacion:
    codigo: CodigoTextoCatalogo
    nombre: TextoCatalogo


def _validar_json_catalogo(value: object, campo: str) -> None:
    if not isinstance(value, (list, dict)):
        raise DomainValidationError(f"{campo} debe ser list o dict.")


def _validar_numero_opcional(value: object, campo: str) -> None:
    if value is not None and not isinstance(value, (int, float)):
        raise DomainValidationError(f"{campo} debe ser numerico.")


__all__ = [
    "CatAmbiente",
    "CatCodigoSustento",
    "CatDocumentoSustento",
    "CatFormaPago",
    "CatImpuesto",
    "CatImpuestoRetencion",
    "CatRetencionIsd",
    "CatRetencionIva",
    "CatRetencionIvaPreRenta",
    "CatRetencionRenta",
    "CatTarifaIce",
    "CatTarifaIva",
    "CatTipoComprobante",
    "CatTipoEmision",
    "CatTipoIdentificacion",
]

