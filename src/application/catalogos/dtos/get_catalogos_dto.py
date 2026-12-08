from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.domain.catalogos.entities.catalogos import (
    CatAmbiente,
    CatCodigoSustento,
    CatDocumentoSustento,
    CatFormaPago,
    CatImpuesto,
    CatImpuestoRetencion,
    CatRetencionIsd,
    CatRetencionIva,
    CatRetencionIvaPreRenta,
    CatRetencionRenta,
    CatTarifaIce,
    CatTarifaIva,
    CatTipoComprobante,
    CatTipoEmision,
    CatTipoIdentificacion,
)
from src.domain.catalogos.value_objects.catalogo import CodigoEnteroCatalogo, CodigoTextoCatalogo
from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class GetCatAmbienteInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class GetCatAmbienteOutput:
    codigo: int
    nombre: str

    @classmethod
    def from_domain(cls, catalogo: CatAmbiente) -> "GetCatAmbienteOutput":
        return cls(codigo=catalogo.codigo.valor, nombre=catalogo.nombre.valor)


@dataclass(frozen=True)
class GetCatCodigoSustentoInput:
    codigo: str

    def to_domain_key(self) -> CodigoTextoCatalogo:
        return CodigoTextoCatalogo(self.codigo)


@dataclass(frozen=True)
class GetCatCodigoSustentoOutput:
    codigo: str
    tipo: str
    cod_tipo_comprobante: list[Any] | dict[str, Any]

    @classmethod
    def from_domain(cls, catalogo: CatCodigoSustento) -> "GetCatCodigoSustentoOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            tipo=catalogo.tipo.valor,
            cod_tipo_comprobante=catalogo.cod_tipo_comprobante,
        )


@dataclass(frozen=True)
class GetCatDocumentoSustentoInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class GetCatDocumentoSustentoOutput:
    codigo: int
    tipo: str
    transaccion: list[Any] | dict[str, Any] | None
    sustento: list[Any] | dict[str, Any] | None

    @classmethod
    def from_domain(
        cls, catalogo: CatDocumentoSustento
    ) -> "GetCatDocumentoSustentoOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            tipo=catalogo.tipo.valor,
            transaccion=catalogo.transaccion,
            sustento=catalogo.sustento,
        )


@dataclass(frozen=True)
class GetCatFormaPagoInput:
    codigo: str

    def to_domain_key(self) -> CodigoTextoCatalogo:
        return CodigoTextoCatalogo(self.codigo)


@dataclass(frozen=True)
class GetCatFormaPagoOutput:
    codigo: str
    nombre: str

    @classmethod
    def from_domain(cls, catalogo: CatFormaPago) -> "GetCatFormaPagoOutput":
        return cls(codigo=catalogo.codigo.valor, nombre=catalogo.nombre.valor)


@dataclass(frozen=True)
class GetCatImpuestoInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class GetCatImpuestoOutput:
    codigo: int
    impuesto: str

    @classmethod
    def from_domain(cls, catalogo: CatImpuesto) -> "GetCatImpuestoOutput":
        return cls(codigo=catalogo.codigo.valor, impuesto=catalogo.impuesto.valor)


@dataclass(frozen=True)
class GetCatImpuestoRetencionInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class GetCatImpuestoRetencionOutput:
    codigo: int
    descripcion: str

    @classmethod
    def from_domain(
        cls, catalogo: CatImpuestoRetencion
    ) -> "GetCatImpuestoRetencionOutput":
        return cls(codigo=catalogo.codigo.valor, descripcion=catalogo.descripcion.valor)


@dataclass(frozen=True)
class GetCatRetencionIsdInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class GetCatRetencionIsdOutput:
    codigo: int
    porcentaje: float
    descripcion: str

    @classmethod
    def from_domain(cls, catalogo: CatRetencionIsd) -> "GetCatRetencionIsdOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            porcentaje=catalogo.porcentaje.valor,
            descripcion=catalogo.descripcion.valor,
        )


@dataclass(frozen=True)
class GetCatRetencionIvaInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class GetCatRetencionIvaOutput:
    codigo: int
    porcentaje: float
    descripcion: str

    @classmethod
    def from_domain(cls, catalogo: CatRetencionIva) -> "GetCatRetencionIvaOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            porcentaje=catalogo.porcentaje.valor,
            descripcion=catalogo.descripcion.valor,
        )


@dataclass(frozen=True)
class GetCatRetencionIvaPreRentaInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class GetCatRetencionIvaPreRentaOutput:
    codigo: int
    porcentaje: float
    descripcion: str
    tarifa: float | None

    @classmethod
    def from_domain(
        cls, catalogo: CatRetencionIvaPreRenta
    ) -> "GetCatRetencionIvaPreRentaOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            porcentaje=catalogo.porcentaje.valor,
            descripcion=catalogo.descripcion.valor,
            tarifa=catalogo.tarifa,
        )


@dataclass(frozen=True)
class GetCatRetencionRentaInput:
    id: int

    def __post_init__(self) -> None:
        if not isinstance(self.id, int) or self.id <= 0:
            raise DomainValidationError("id debe ser entero mayor a cero.")


@dataclass(frozen=True)
class GetCatRetencionRentaOutput:
    id: int | None
    descripcion: str
    porcentaje_desde: float
    porcentaje_hasta: float
    codigo: str

    @classmethod
    def from_domain(cls, catalogo: CatRetencionRenta) -> "GetCatRetencionRentaOutput":
        return cls(
            id=catalogo.id,
            descripcion=catalogo.descripcion.valor,
            porcentaje_desde=catalogo.porcentaje_desde.valor,
            porcentaje_hasta=catalogo.porcentaje_hasta.valor,
            codigo=catalogo.codigo.valor,
        )


@dataclass(frozen=True)
class GetCatTarifaIceInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class GetCatTarifaIceOutput:
    codigo: int
    descripcion: str
    tarifa_advalorem: float | None
    tarifa_especifica: float | None

    @classmethod
    def from_domain(cls, catalogo: CatTarifaIce) -> "GetCatTarifaIceOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            descripcion=catalogo.descripcion.valor,
            tarifa_advalorem=catalogo.tarifa_advalorem,
            tarifa_especifica=catalogo.tarifa_especifica,
        )


@dataclass(frozen=True)
class GetCatTarifaIvaInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class GetCatTarifaIvaOutput:
    codigo: int
    porcentaje: float
    descripcion: str

    @classmethod
    def from_domain(cls, catalogo: CatTarifaIva) -> "GetCatTarifaIvaOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            porcentaje=catalogo.porcentaje.valor,
            descripcion=catalogo.descripcion.valor,
        )


@dataclass(frozen=True)
class GetCatTipoComprobanteInput:
    codigo: str

    def to_domain_key(self) -> CodigoTextoCatalogo:
        return CodigoTextoCatalogo(self.codigo)


@dataclass(frozen=True)
class GetCatTipoComprobanteOutput:
    codigo: str
    nombre: str
    cod_portal_sri: int | None

    @classmethod
    def from_domain(
        cls, catalogo: CatTipoComprobante
    ) -> "GetCatTipoComprobanteOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            nombre=catalogo.nombre.valor,
            cod_portal_sri=catalogo.cod_portal_sri,
        )


@dataclass(frozen=True)
class GetCatTipoEmisionInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class GetCatTipoEmisionOutput:
    codigo: int
    descripcion: str

    @classmethod
    def from_domain(cls, catalogo: CatTipoEmision) -> "GetCatTipoEmisionOutput":
        return cls(codigo=catalogo.codigo.valor, descripcion=catalogo.descripcion.valor)


@dataclass(frozen=True)
class GetCatTipoIdentificacionInput:
    codigo: str

    def to_domain_key(self) -> CodigoTextoCatalogo:
        return CodigoTextoCatalogo(self.codigo)


@dataclass(frozen=True)
class GetCatTipoIdentificacionOutput:
    codigo: str
    nombre: str

    @classmethod
    def from_domain(
        cls, catalogo: CatTipoIdentificacion
    ) -> "GetCatTipoIdentificacionOutput":
        return cls(codigo=catalogo.codigo.valor, nombre=catalogo.nombre.valor)
