from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.application.emision.dtos.factura.upsert_factura_dto import (
    UpsertFacturaDetalleAdicionalInput,
    UpsertFacturaDetalleInput,
    UpsertFacturaImpuestoDetalleInput,
    UpsertFacturaInfoAdicionalInput,
)
from src.application.emision.dtos.parsing import build, coerce_float, coerce_int, parse_date, strip_or_none
from src.domain.emision.entities.nota_credito import NotaCredito
from src.domain.emision.value_objects.contacto import CorreoElectronico, EstadoSri
from src.domain.emision.value_objects.identificadores import (
    Ambiente,
    ClaveAcceso,
    CodigoDocumento,
    Establecimiento,
    IdentificacionTributaria,
    NumeroDocumentoSustento,
    PuntoEmision,
    Secuencial,
    TipoEmision,
    TipoIdentificacion,
)
from src.domain.emision.value_objects.montos import MontoNoNegativo


@dataclass(frozen=True)
class UpsertNotaCreditoInput:
    ambiente: int | str
    tipo_emision: int | str
    empresa: int | str
    fecha_emision: str
    tipo_id_comprador: str
    razon_social_comprador: str
    id_comprador: str
    correo_comprador: str | None
    estab: str
    pto_emi: str
    secuencial: str
    cod_doc_modificado: str
    num_doc_modificado: str
    fecha_emision_doc_sustento: str
    motivo: str
    cod_doc: str = "04"
    estado_sri: str = "PENDIENTE"
    direccion_comprador: str | None = None
    telefono_comprador: str | None = None
    pk_cliente: str | None = None
    propina: int | float | str = 0
    moneda: str | None = None
    estado_consolidacion: str | None = None
    detalles: list[UpsertFacturaDetalleInput] = field(default_factory=list)
    info_adicional: list[UpsertFacturaInfoAdicionalInput] = field(default_factory=list)

    @classmethod
    def from_payload(cls, data: dict[str, Any], empresa: int) -> "UpsertNotaCreditoInput":
        """Construye el input desde el JSON de /recibir (formato del API anterior)."""
        campos = dict(data)
        campos["empresa"] = empresa
        campos.setdefault("correo_comprador", None)  # el correo es opcional

        detalles = []
        for d in campos.pop("detalles", None) or []:
            d = dict(d)
            # En notas de credito el codigo del item se llama codigo_interno / codigo_adicional.
            d.setdefault("codigo_principal", d.get("codigo_interno"))
            d.setdefault("codigo_auxiliar", d.get("codigo_adicional"))
            if "precio_total_sin_impuestos" not in d:
                d["precio_total_sin_impuestos"] = d.get("precio_total_sin_impuesto")
            d.setdefault("descuento", 0)
            d["impuestos"] = [build(UpsertFacturaImpuestoDetalleInput, i) for i in d.get("impuestos") or []]
            d["detalles_adicionales"] = [
                build(UpsertFacturaDetalleAdicionalInput, a) for a in d.get("detalles_adicionales") or []
            ]
            detalles.append(build(UpsertFacturaDetalleInput, d))

        info = [build(UpsertFacturaInfoAdicionalInput, i) for i in campos.pop("info_adicional", None) or []]
        return build(cls, {**campos, "detalles": detalles, "info_adicional": info})

    def to_domain(self, clave_acceso: str) -> NotaCredito:
        return NotaCredito(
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
            tipo_id_comprador=TipoIdentificacion(self.tipo_id_comprador.strip()),
            razon_social_comprador=self.razon_social_comprador.strip(),
            id_comprador=IdentificacionTributaria(self.id_comprador.strip()),
            correo_comprador=CorreoElectronico(correo) if (correo := strip_or_none(self.correo_comprador)) else None,
            cod_doc_modificado=CodigoDocumento(self.cod_doc_modificado.strip()),
            num_doc_modificado=NumeroDocumentoSustento(self.num_doc_modificado.strip()),
            fecha_emision_doc_sustento=parse_date(self.fecha_emision_doc_sustento, "fecha_emision_doc_sustento"),
            motivo=self.motivo.strip(),
            estado_sri=EstadoSri(self.estado_sri.strip()),
            propina=MontoNoNegativo(coerce_float(self.propina, "propina")),
            direccion_comprador=strip_or_none(self.direccion_comprador),
            telefono_comprador=strip_or_none(self.telefono_comprador),
            moneda=strip_or_none(self.moneda),
            estado_consolidacion=strip_or_none(self.estado_consolidacion),
            pk_cliente=strip_or_none(self.pk_cliente),
            detalles=[d.to_domain() for d in self.detalles],
            info_adicional=[i.to_domain() for i in self.info_adicional],
        )
