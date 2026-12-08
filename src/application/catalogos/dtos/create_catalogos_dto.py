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
from src.domain.catalogos.value_objects.catalogo import (
    CodigoEnteroCatalogo,
    CodigoTarifaCatalogo,
    CodigoTextoCatalogo,
    PorcentajeCatalogo,
    TextoCatalogo,
)


@dataclass(frozen=True)
class CreateCatAmbienteInput:
    codigo: int
    nombre: str

    def to_domain(self) -> CatAmbiente:
        return CatAmbiente(
            codigo=CodigoEnteroCatalogo(self.codigo),
            nombre=TextoCatalogo(self.nombre),
        )


@dataclass(frozen=True)
class CreateCatAmbienteOutput:
    codigo: int
    nombre: str

    @classmethod
    def from_domain(cls, catalogo: CatAmbiente) -> "CreateCatAmbienteOutput":
        return cls(codigo=catalogo.codigo.valor, nombre=catalogo.nombre.valor)


@dataclass(frozen=True)
class CreateCatCodigoSustentoInput:
    codigo: str
    tipo: str
    cod_tipo_comprobante: list[Any] | dict[str, Any]

    def to_domain(self) -> CatCodigoSustento:
        return CatCodigoSustento(
            codigo=CodigoTextoCatalogo(self.codigo),
            tipo=TextoCatalogo(self.tipo),
            cod_tipo_comprobante=self.cod_tipo_comprobante,
        )


@dataclass(frozen=True)
class CreateCatCodigoSustentoOutput:
    codigo: str
    tipo: str
    cod_tipo_comprobante: list[Any] | dict[str, Any]

    @classmethod
    def from_domain(
        cls, catalogo: CatCodigoSustento
    ) -> "CreateCatCodigoSustentoOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            tipo=catalogo.tipo.valor,
            cod_tipo_comprobante=catalogo.cod_tipo_comprobante,
        )


@dataclass(frozen=True)
class CreateCatDocumentoSustentoInput:
    codigo: int
    tipo: str
    transaccion: list[Any] | dict[str, Any] | None = None
    sustento: list[Any] | dict[str, Any] | None = None

    def to_domain(self) -> CatDocumentoSustento:
        return CatDocumentoSustento(
            codigo=CodigoEnteroCatalogo(self.codigo),
            tipo=TextoCatalogo(self.tipo),
            transaccion=self.transaccion,
            sustento=self.sustento,
        )


@dataclass(frozen=True)
class CreateCatDocumentoSustentoOutput:
    codigo: int
    tipo: str
    transaccion: list[Any] | dict[str, Any] | None
    sustento: list[Any] | dict[str, Any] | None

    @classmethod
    def from_domain(
        cls, catalogo: CatDocumentoSustento
    ) -> "CreateCatDocumentoSustentoOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            tipo=catalogo.tipo.valor,
            transaccion=catalogo.transaccion,
            sustento=catalogo.sustento,
        )


@dataclass(frozen=True)
class CreateCatFormaPagoInput:
    codigo: str
    nombre: str

    def to_domain(self) -> CatFormaPago:
        return CatFormaPago(
            codigo=CodigoTextoCatalogo(self.codigo),
            nombre=TextoCatalogo(self.nombre),
        )


@dataclass(frozen=True)
class CreateCatFormaPagoOutput:
    codigo: str
    nombre: str

    @classmethod
    def from_domain(cls, catalogo: CatFormaPago) -> "CreateCatFormaPagoOutput":
        return cls(codigo=catalogo.codigo.valor, nombre=catalogo.nombre.valor)


@dataclass(frozen=True)
class CreateCatImpuestoInput:
    codigo: int
    impuesto: str

    def to_domain(self) -> CatImpuesto:
        return CatImpuesto(
            codigo=CodigoEnteroCatalogo(self.codigo),
            impuesto=TextoCatalogo(self.impuesto),
        )


@dataclass(frozen=True)
class CreateCatImpuestoOutput:
    codigo: int
    impuesto: str

    @classmethod
    def from_domain(cls, catalogo: CatImpuesto) -> "CreateCatImpuestoOutput":
        return cls(codigo=catalogo.codigo.valor, impuesto=catalogo.impuesto.valor)


@dataclass(frozen=True)
class CreateCatImpuestoRetencionInput:
    codigo: int
    descripcion: str

    def to_domain(self) -> CatImpuestoRetencion:
        return CatImpuestoRetencion(
            codigo=CodigoEnteroCatalogo(self.codigo),
            descripcion=TextoCatalogo(self.descripcion),
        )


@dataclass(frozen=True)
class CreateCatImpuestoRetencionOutput:
    codigo: int
    descripcion: str

    @classmethod
    def from_domain(
        cls, catalogo: CatImpuestoRetencion
    ) -> "CreateCatImpuestoRetencionOutput":
        return cls(codigo=catalogo.codigo.valor, descripcion=catalogo.descripcion.valor)


@dataclass(frozen=True)
class CreateCatRetencionIsdInput:
    codigo: int
    porcentaje: float
    descripcion: str

    def to_domain(self) -> CatRetencionIsd:
        return CatRetencionIsd(
            codigo=CodigoEnteroCatalogo(self.codigo),
            porcentaje=PorcentajeCatalogo(self.porcentaje),
            descripcion=TextoCatalogo(self.descripcion),
        )


@dataclass(frozen=True)
class CreateCatRetencionIsdOutput:
    codigo: int
    porcentaje: float
    descripcion: str

    @classmethod
    def from_domain(
        cls, catalogo: CatRetencionIsd
    ) -> "CreateCatRetencionIsdOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            porcentaje=catalogo.porcentaje.valor,
            descripcion=catalogo.descripcion.valor,
        )


@dataclass(frozen=True)
class CreateCatRetencionIvaInput:
    codigo: int
    porcentaje: float
    descripcion: str

    def to_domain(self) -> CatRetencionIva:
        return CatRetencionIva(
            codigo=CodigoEnteroCatalogo(self.codigo),
            porcentaje=PorcentajeCatalogo(self.porcentaje),
            descripcion=TextoCatalogo(self.descripcion),
        )


@dataclass(frozen=True)
class CreateCatRetencionIvaOutput:
    codigo: int
    porcentaje: float
    descripcion: str

    @classmethod
    def from_domain(
        cls, catalogo: CatRetencionIva
    ) -> "CreateCatRetencionIvaOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            porcentaje=catalogo.porcentaje.valor,
            descripcion=catalogo.descripcion.valor,
        )


@dataclass(frozen=True)
class CreateCatRetencionIvaPreRentaInput:
    codigo: int
    porcentaje: float
    descripcion: str
    tarifa: float | None = None

    def to_domain(self) -> CatRetencionIvaPreRenta:
        return CatRetencionIvaPreRenta(
            codigo=CodigoEnteroCatalogo(self.codigo),
            porcentaje=PorcentajeCatalogo(self.porcentaje),
            descripcion=TextoCatalogo(self.descripcion),
            tarifa=self.tarifa,
        )


@dataclass(frozen=True)
class CreateCatRetencionIvaPreRentaOutput:
    codigo: int
    porcentaje: float
    descripcion: str
    tarifa: float | None

    @classmethod
    def from_domain(
        cls, catalogo: CatRetencionIvaPreRenta
    ) -> "CreateCatRetencionIvaPreRentaOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            porcentaje=catalogo.porcentaje.valor,
            descripcion=catalogo.descripcion.valor,
            tarifa=catalogo.tarifa,
        )


@dataclass(frozen=True)
class CreateCatRetencionRentaInput:
    descripcion: str
    porcentaje_desde: float
    porcentaje_hasta: float
    codigo: str
    id: int | None = None

    def to_domain(self) -> CatRetencionRenta:
        return CatRetencionRenta(
            id=self.id,
            descripcion=TextoCatalogo(self.descripcion),
            porcentaje_desde=PorcentajeCatalogo(self.porcentaje_desde),
            porcentaje_hasta=PorcentajeCatalogo(self.porcentaje_hasta),
            codigo=CodigoTextoCatalogo(self.codigo),
        )


@dataclass(frozen=True)
class CreateCatRetencionRentaOutput:
    id: int | None
    descripcion: str
    porcentaje_desde: float
    porcentaje_hasta: float
    codigo: str

    @classmethod
    def from_domain(
        cls, catalogo: CatRetencionRenta
    ) -> "CreateCatRetencionRentaOutput":
        return cls(
            id=catalogo.id,
            descripcion=catalogo.descripcion.valor,
            porcentaje_desde=catalogo.porcentaje_desde.valor,
            porcentaje_hasta=catalogo.porcentaje_hasta.valor,
            codigo=catalogo.codigo.valor,
        )


@dataclass(frozen=True)
class CreateCatTarifaIceInput:
    codigo: int
    descripcion: str
    tarifa_advalorem: float | None = None
    tarifa_especifica: float | None = None

    def to_domain(self) -> CatTarifaIce:
        return CatTarifaIce(
            codigo=CodigoEnteroCatalogo(self.codigo),
            descripcion=TextoCatalogo(self.descripcion),
            tarifa_advalorem=self.tarifa_advalorem,
            tarifa_especifica=self.tarifa_especifica,
        )


@dataclass(frozen=True)
class CreateCatTarifaIceOutput:
    codigo: int
    descripcion: str
    tarifa_advalorem: float | None
    tarifa_especifica: float | None

    @classmethod
    def from_domain(cls, catalogo: CatTarifaIce) -> "CreateCatTarifaIceOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            descripcion=catalogo.descripcion.valor,
            tarifa_advalorem=catalogo.tarifa_advalorem,
            tarifa_especifica=catalogo.tarifa_especifica,
        )


@dataclass(frozen=True)
class CreateCatTarifaIvaInput:
    codigo: int
    porcentaje: float
    descripcion: str

    def to_domain(self) -> CatTarifaIva:
        return CatTarifaIva(
            codigo=CodigoTarifaCatalogo(self.codigo),
            porcentaje=PorcentajeCatalogo(self.porcentaje),
            descripcion=TextoCatalogo(self.descripcion),
        )


@dataclass(frozen=True)
class CreateCatTarifaIvaOutput:
    codigo: int
    porcentaje: float
    descripcion: str

    @classmethod
    def from_domain(cls, catalogo: CatTarifaIva) -> "CreateCatTarifaIvaOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            porcentaje=catalogo.porcentaje.valor,
            descripcion=catalogo.descripcion.valor,
        )


@dataclass(frozen=True)
class CreateCatTipoComprobanteInput:
    codigo: str
    nombre: str
    cod_portal_sri: int | None = None

    def to_domain(self) -> CatTipoComprobante:
        return CatTipoComprobante(
            codigo=CodigoTextoCatalogo(self.codigo),
            nombre=TextoCatalogo(self.nombre),
            cod_portal_sri=self.cod_portal_sri,
        )


@dataclass(frozen=True)
class CreateCatTipoComprobanteOutput:
    codigo: str
    nombre: str
    cod_portal_sri: int | None

    @classmethod
    def from_domain(
        cls, catalogo: CatTipoComprobante
    ) -> "CreateCatTipoComprobanteOutput":
        return cls(
            codigo=catalogo.codigo.valor,
            nombre=catalogo.nombre.valor,
            cod_portal_sri=catalogo.cod_portal_sri,
        )


@dataclass(frozen=True)
class CreateCatTipoEmisionInput:
    codigo: int
    descripcion: str

    def to_domain(self) -> CatTipoEmision:
        return CatTipoEmision(
            codigo=CodigoEnteroCatalogo(self.codigo),
            descripcion=TextoCatalogo(self.descripcion),
        )


@dataclass(frozen=True)
class CreateCatTipoEmisionOutput:
    codigo: int
    descripcion: str

    @classmethod
    def from_domain(cls, catalogo: CatTipoEmision) -> "CreateCatTipoEmisionOutput":
        return cls(codigo=catalogo.codigo.valor, descripcion=catalogo.descripcion.valor)


@dataclass(frozen=True)
class CreateCatTipoIdentificacionInput:
    codigo: str
    nombre: str

    def to_domain(self) -> CatTipoIdentificacion:
        return CatTipoIdentificacion(
            codigo=CodigoTextoCatalogo(self.codigo),
            nombre=TextoCatalogo(self.nombre),
        )


@dataclass(frozen=True)
class CreateCatTipoIdentificacionOutput:
    codigo: str
    nombre: str

    @classmethod
    def from_domain(
        cls, catalogo: CatTipoIdentificacion
    ) -> "CreateCatTipoIdentificacionOutput":
        return cls(codigo=catalogo.codigo.valor, nombre=catalogo.nombre.valor)
