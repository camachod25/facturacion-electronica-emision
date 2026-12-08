from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.application.emision.dtos.factura.upsert_factura_dto import (
    UpsertFacturaImpuestoDetalleInput,
    UpsertFacturaInfoAdicionalInput,
    UpsertFacturaPagoInput,
)
from src.application.emision.dtos.liquidacion.upsert_liquidacion_dto import (
    UpsertImpuestoReembolsoInput,
    UpsertReembolsoLiquidacionInput,
)
from src.application.emision.dtos.parsing import (
    build,
    coerce_float,
    coerce_int,
    coerce_optional_int,
    parse_date,
    strip_or_none,
)
from src.domain.emision.entities.componentes import DocumentoSustentoRetencion, RetencionDocumentoSustento
from src.domain.emision.entities.retencion import Retencion
from src.domain.emision.value_objects.contacto import CorreoElectronico, EstadoSri
from src.domain.emision.value_objects.identificadores import (
    Ambiente,
    ClaveAcceso,
    CodigoCatalogo,
    CodigoDocumento,
    CodigoRetencion,
    Establecimiento,
    IdentificacionTributaria,
    NumeroAutorizacion,
    NumeroDocumentoSustento,
    PuntoEmision,
    Secuencial,
    TipoEmision,
    TipoIdentificacion,
)
from src.domain.emision.value_objects.montos import MontoNoNegativo, PorcentajeRetencion
from src.domain.emision.value_objects.periodo_fiscal import PeriodoFiscalRetencion


def _fecha_opcional(valor, nombre: str):
    return parse_date(valor, nombre) if valor not in (None, "") else None


def _monto_opcional(valor, nombre: str):
    return MontoNoNegativo(coerce_float(valor, nombre)) if valor not in (None, "") else None


@dataclass(frozen=True)
class UpsertRetencionDetalleInput:
    codigo: int | str
    codigo_retencion: str
    base_imponible: int | float | str
    porcentaje_retener: int | float | str
    valor_retenido: int | float | str
    fecha_pago_div: str | None = None
    im_renta_soc: int | float | str | None = None
    ejer_fis_ut_div: int | str | None = None
    num_caj_ban: int | str | None = None
    prec_caj_ban: int | float | str | None = None

    def to_domain(self) -> RetencionDocumentoSustento:
        return RetencionDocumentoSustento(
            codigo=coerce_int(self.codigo, "codigo"),
            codigo_retencion=CodigoRetencion(str(self.codigo_retencion)),
            base_imponible=MontoNoNegativo(coerce_float(self.base_imponible, "base_imponible")),
            porcentaje_retener=PorcentajeRetencion(coerce_float(self.porcentaje_retener, "porcentaje_retener")),
            valor_retenido=MontoNoNegativo(coerce_float(self.valor_retenido, "valor_retenido")),
            fecha_pago_div=_fecha_opcional(self.fecha_pago_div, "fecha_pago_div"),
            im_renta_soc=_monto_opcional(self.im_renta_soc, "im_renta_soc"),
            ejer_fis_ut_div=coerce_optional_int(self.ejer_fis_ut_div, "ejer_fis_ut_div"),
            num_caj_ban=coerce_optional_int(self.num_caj_ban, "num_caj_ban"),
            prec_caj_ban=_monto_opcional(self.prec_caj_ban, "prec_caj_ban"),
        )


def _codigo_opcional(valor):
    texto = strip_or_none(str(valor)) if valor is not None else None
    return CodigoCatalogo(texto) if texto else None


@dataclass(frozen=True)
class UpsertDocSustentoInput:
    cod_sustento: str
    cod_doc_sustento: str
    num_doc_sustento: str
    fecha_emision_doc_sustento: str
    num_aut_doc_sustento: str
    pago_ext_loc: str
    fecha_registro_fiscal: str | None = None
    tipo_regi: str | None = None
    pago_efec_pago: str | None = None
    aplic_conv_dob_trib: str | None = None
    pag_ext_suj_ret_nor_leg: str | None = None
    pago_reg_fis: str | None = None
    impuestos_doc_sustento: list[UpsertFacturaImpuestoDetalleInput] = field(default_factory=list)
    retenciones: list[UpsertRetencionDetalleInput] = field(default_factory=list)
    pagos: list[UpsertFacturaPagoInput] = field(default_factory=list)
    reembolsos: list[UpsertReembolsoLiquidacionInput] = field(default_factory=list)

    @classmethod
    def from_payload(cls, d: dict[str, Any]) -> "UpsertDocSustentoInput":
        reembolsos = []
        for r in d.get("reembolsos") or []:
            r = dict(r)
            r["impuestos"] = [build(UpsertImpuestoReembolsoInput, i) for i in r.get("impuestos") or []]
            reembolsos.append(build(UpsertReembolsoLiquidacionInput, r))
        return build(
            cls,
            {
                **d,
                "impuestos_doc_sustento": [
                    build(UpsertFacturaImpuestoDetalleInput, i) for i in d.get("impuestos_doc_sustento") or []
                ],
                "retenciones": [build(UpsertRetencionDetalleInput, r) for r in d.get("retenciones") or []],
                "pagos": [build(UpsertFacturaPagoInput, p) for p in d.get("pagos") or []],
                "reembolsos": reembolsos,
            },
        )

    def to_domain(self) -> DocumentoSustentoRetencion:
        return DocumentoSustentoRetencion(
            cod_sustento=CodigoCatalogo(str(self.cod_sustento).strip()),
            num_doc_sustento=NumeroDocumentoSustento(str(self.num_doc_sustento).strip()),
            fecha_emision_doc_sustento=parse_date(self.fecha_emision_doc_sustento, "fecha_emision_doc_sustento"),
            fecha_registro_fiscal=_fecha_opcional(self.fecha_registro_fiscal, "fecha_registro_fiscal"),
            num_aut_doc_sustento=NumeroAutorizacion(str(self.num_aut_doc_sustento).strip()),
            pago_ext_loc=CodigoCatalogo(str(self.pago_ext_loc).strip()),
            tipo_regi=_codigo_opcional(self.tipo_regi),
            pago_efec_pago=_codigo_opcional(self.pago_efec_pago),
            aplic_conv_dob_trib=_codigo_opcional(self.aplic_conv_dob_trib),
            pag_ext_suj_ret_nor_leg=_codigo_opcional(self.pag_ext_suj_ret_nor_leg),
            pago_reg_fis=_codigo_opcional(self.pago_reg_fis),
            cod_doc_sustento=CodigoCatalogo(str(self.cod_doc_sustento).strip()),
            retenciones=[r.to_domain() for r in self.retenciones],
            impuestos=[i.to_domain() for i in self.impuestos_doc_sustento],
            pagos=[p.to_domain() for p in self.pagos],
            reembolsos=[r.to_domain() for r in self.reembolsos],
        )


@dataclass(frozen=True)
class UpsertRetencionInput:
    ambiente: int | str
    tipo_emision: int | str
    empresa: int | str
    fecha_emision: str
    tipo_id_sujeto_retenido: str
    razon_social_sujeto_retenido: str
    id_sujeto_retenido: str
    correo_sujeto_retenido: str | None
    periodo_fiscal: str
    estab: str
    pto_emi: str
    secuencial: str
    cod_doc: str = "07"
    estado_sri: str = "PENDIENTE"
    tipo_sujeto_retenido: str | None = None
    tipo_rel: str | None = "SI"
    direccion_sujeto_retenido: str | None = None
    telefono_sujeto_retenido: str | None = None
    pk_cliente: str | None = None
    estado_consolidacion: str | None = None
    docs_sustento: list[UpsertDocSustentoInput] = field(default_factory=list)
    info_adicional: list[UpsertFacturaInfoAdicionalInput] = field(default_factory=list)

    @classmethod
    def from_payload(cls, data: dict[str, Any], empresa: int) -> "UpsertRetencionInput":
        campos = dict(data)
        campos["empresa"] = empresa
        campos.setdefault("correo_sujeto_retenido", None)  # el correo es opcional
        docs = campos.get("docs_sustento") or []
        return build(
            cls,
            {
                **campos,
                "docs_sustento": [UpsertDocSustentoInput.from_payload(d) for d in docs],
                "info_adicional": [build(UpsertFacturaInfoAdicionalInput, i) for i in campos.get("info_adicional") or []],
            },
        )

    def to_domain(self, clave_acceso: str) -> Retencion:
        from src.domain.errors.domain_errors import DomainValidationError

        if not self.docs_sustento:
            raise DomainValidationError("docs_sustento es obligatorio")
        return Retencion(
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
            tipo_id_sujeto_retenido=TipoIdentificacion(self.tipo_id_sujeto_retenido.strip()),
            razon_social_sujeto_retenido=self.razon_social_sujeto_retenido.strip(),
            id_sujeto_retenido=IdentificacionTributaria(self.id_sujeto_retenido.strip()),
            correo_sujeto_retenido=CorreoElectronico(correo) if (correo := strip_or_none(self.correo_sujeto_retenido)) else None,
            periodo_fiscal=PeriodoFiscalRetencion(self.periodo_fiscal),
            estado_sri=EstadoSri(self.estado_sri.strip()),
            tipo_sujeto_retenido=strip_or_none(self.tipo_sujeto_retenido),
            tipo_rel=strip_or_none(self.tipo_rel),
            direccion_sujeto_retenido=strip_or_none(self.direccion_sujeto_retenido),
            telefono_sujeto_retenido=strip_or_none(self.telefono_sujeto_retenido),
            pk_cliente=strip_or_none(self.pk_cliente),
            estado_consolidacion=strip_or_none(self.estado_consolidacion),
            docs_sustento=[d.to_domain() for d in self.docs_sustento],
            info_adicional=[i.to_domain() for i in self.info_adicional],
        )
