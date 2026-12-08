from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.application.emision.dtos.factura.upsert_factura_dto import (
    UpsertFacturaDetalleAdicionalInput,
    UpsertFacturaDetalleInput,
    UpsertFacturaImpuestoDetalleInput,
    UpsertFacturaInfoAdicionalInput,
    UpsertFacturaPagoInput,
)
from src.application.emision.dtos.parsing import (
    build,
    coerce_float,
    coerce_int,
    coerce_optional_int,
    parse_date,
    strip_or_none,
)
from src.domain.emision.entities.componentes import ImpuestoReembolso, ReembolsoLiquidacion
from src.domain.emision.entities.liquidacion import Liquidacion
from src.domain.emision.value_objects.contacto import CorreoElectronico, EstadoSri
from src.domain.emision.value_objects.identificadores import (
    Ambiente,
    ClaveAcceso,
    CodigoDocumento,
    Establecimiento,
    IdentificacionTributaria,
    PuntoEmision,
    Secuencial,
    TipoEmision,
    TipoIdentificacion,
)
from src.domain.emision.value_objects.montos import MontoNoNegativo, TarifaNoNegativa
from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class UpsertImpuestoReembolsoInput:
    codigo: int | str
    codigo_porcentaje: int | str
    tarifa: int | float | str
    base_imponible: int | float | str
    impuesto: int | float | str

    def to_domain(self) -> ImpuestoReembolso:
        return ImpuestoReembolso(
            codigo=coerce_int(self.codigo, "codigo"),
            codigo_porcentaje=coerce_int(self.codigo_porcentaje, "codigo_porcentaje"),
            tarifa=TarifaNoNegativa(coerce_float(self.tarifa, "tarifa")),
            base_imponible=MontoNoNegativo(coerce_float(self.base_imponible, "base_imponible")),
            impuesto=MontoNoNegativo(coerce_float(self.impuesto, "impuesto")),
        )


@dataclass(frozen=True)
class UpsertReembolsoLiquidacionInput:
    tipo_id_proveedor: str
    id_proveedor: str
    cod_pais_pago_proveedor: str
    tipo_proveedor: str
    cod_doc_reembolso: str
    estab_doc_reembolso: str
    pto_emi_reembolso: str
    secuencial_reembolso: str
    fecha_emision_reembolso: str
    num_autorizacion_reembolso: str
    impuestos: list[UpsertImpuestoReembolsoInput] = field(default_factory=list)

    def to_domain(self) -> ReembolsoLiquidacion:
        if not self.impuestos:
            raise DomainValidationError("impuestos es obligatorio en cada reembolso")
        return ReembolsoLiquidacion(
            tipo_id_proveedor=str(self.tipo_id_proveedor).strip(),
            id_proveedor=str(self.id_proveedor).strip(),
            cod_pais_pago_proveedor=str(self.cod_pais_pago_proveedor).strip(),
            tipo_proveedor=str(self.tipo_proveedor).strip(),
            cod_doc_reembolso=str(self.cod_doc_reembolso).strip(),
            estab_doc_reembolso=str(self.estab_doc_reembolso).strip(),
            pto_emi_reembolso=str(self.pto_emi_reembolso).strip(),
            secuencial_reembolso=str(self.secuencial_reembolso).strip(),
            fecha_emision_reembolso=parse_date(self.fecha_emision_reembolso, "fecha_emision_reembolso"),
            num_autorizacion_reembolso=str(self.num_autorizacion_reembolso).strip(),
            impuestos=[i.to_domain() for i in self.impuestos],
        )


@dataclass(frozen=True)
class UpsertLiquidacionInput:
    ambiente: int | str
    tipo_emision: int | str
    empresa: int | str
    fecha_emision: str
    tipo_id_proveedor: str
    razon_social_proveedor: str
    id_proveedor: str
    correo_proveedor: str | None
    estab: str
    pto_emi: str
    secuencial: str
    cod_doc: str = "03"
    estado_sri: str = "PENDIENTE"
    direccion_proveedor: str | None = None
    telefono_proveedor: str | None = None
    cod_doc_reembolso: int | str | None = None
    pk_cliente: str | None = None
    propina: int | float | str = 0
    moneda: str | None = None
    estado_consolidacion: str | None = None
    maquina_fiscal_marca: str | None = None
    maquina_fiscal_modelo: str | None = None
    maquina_fiscal_serie: str | None = None
    detalles: list[UpsertFacturaDetalleInput] = field(default_factory=list)
    pagos: list[UpsertFacturaPagoInput] = field(default_factory=list)
    reembolsos: list[UpsertReembolsoLiquidacionInput] = field(default_factory=list)
    info_adicional: list[UpsertFacturaInfoAdicionalInput] = field(default_factory=list)

    @classmethod
    def from_payload(cls, data: dict[str, Any], empresa: int) -> "UpsertLiquidacionInput":
        campos = dict(data)
        campos["empresa"] = empresa
        campos.setdefault("correo_proveedor", None)  # el correo es opcional

        detalles = []
        for d in campos.get("detalles") or []:
            d = dict(d)
            if "precio_total_sin_impuestos" not in d:
                d["precio_total_sin_impuestos"] = d.get("precio_total_sin_impuesto")
            d.setdefault("descuento", 0)
            d["impuestos"] = [build(UpsertFacturaImpuestoDetalleInput, i) for i in d.get("impuestos") or []]
            d["detalles_adicionales"] = [
                build(UpsertFacturaDetalleAdicionalInput, a) for a in d.get("detalles_adicionales") or []
            ]
            detalles.append(build(UpsertFacturaDetalleInput, d))

        reembolsos = []
        for r in campos.get("reembolsos") or []:
            r = dict(r)
            r["impuestos"] = [build(UpsertImpuestoReembolsoInput, i) for i in r.get("impuestos") or []]
            reembolsos.append(build(UpsertReembolsoLiquidacionInput, r))

        return build(
            cls,
            {
                **campos,
                "detalles": detalles,
                "reembolsos": reembolsos,
                "pagos": [build(UpsertFacturaPagoInput, p) for p in campos.get("pagos") or []],
                "info_adicional": [build(UpsertFacturaInfoAdicionalInput, i) for i in campos.get("info_adicional") or []],
            },
        )

    def to_domain(self, clave_acceso: str) -> Liquidacion:
        return Liquidacion(
            id=None,
            ambiente=Ambiente(coerce_int(self.ambiente, "ambiente")),
            tipo_emision=TipoEmision(coerce_int(self.tipo_emision, "tipo_emision")),
            empresa=coerce_int(self.empresa, "empresa"),
            cod_doc=CodigoDocumento(self.cod_doc.strip()),
            estab=Establecimiento(self.estab.strip()),
            pto_emi=PuntoEmision(self.pto_emi.strip()),
            secuencial=Secuencial(self.secuencial.strip()),
            clave_acceso=ClaveAcceso(clave_acceso),
            fecha_emision=parse_date(self.fecha_emision, "fecha_emision"),
            tipo_id_proveedor=TipoIdentificacion(self.tipo_id_proveedor.strip()),
            razon_social_proveedor=self.razon_social_proveedor.strip(),
            id_proveedor=IdentificacionTributaria(self.id_proveedor.strip()),
            correo_proveedor=CorreoElectronico(correo) if (correo := strip_or_none(self.correo_proveedor)) else None,
            estado_sri=EstadoSri(self.estado_sri.strip()),
            propina=MontoNoNegativo(coerce_float(self.propina, "propina")),
            direccion_proveedor=strip_or_none(self.direccion_proveedor),
            telefono_proveedor=strip_or_none(self.telefono_proveedor),
            cod_doc_reembolso=coerce_optional_int(self.cod_doc_reembolso, "cod_doc_reembolso"),
            pk_cliente=strip_or_none(self.pk_cliente),
            moneda=strip_or_none(self.moneda),
            estado_consolidacion=strip_or_none(self.estado_consolidacion),
            maquina_fiscal_marca=strip_or_none(self.maquina_fiscal_marca),
            maquina_fiscal_modelo=strip_or_none(self.maquina_fiscal_modelo),
            maquina_fiscal_serie=strip_or_none(self.maquina_fiscal_serie),
            detalles=[d.to_domain() for d in self.detalles],
            pagos=[p.to_domain() for p in self.pagos],
            reembolsos=[r.to_domain() for r in self.reembolsos],
            info_adicional=[i.to_domain() for i in self.info_adicional],
        )
