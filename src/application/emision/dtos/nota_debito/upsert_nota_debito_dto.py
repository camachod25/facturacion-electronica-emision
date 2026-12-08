from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.application.emision.dtos.factura.upsert_factura_dto import (
    UpsertFacturaImpuestoDetalleInput,
    UpsertFacturaInfoAdicionalInput,
    UpsertFacturaPagoInput,
)
from src.application.emision.dtos.parsing import build, coerce_float, coerce_int, parse_date, strip_or_none
from src.domain.emision.entities.componentes import MotivoNotaDebito
from src.domain.emision.entities.nota_debito import NotaDebito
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
from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class UpsertMotivoNotaDebitoInput:
    razon: str
    valor: int | float | str

    def to_domain(self) -> MotivoNotaDebito:
        return MotivoNotaDebito(razon=self.razon.strip(), valor=MontoNoNegativo(coerce_float(self.valor, "valor")))


@dataclass(frozen=True)
class UpsertNotaDebitoInput:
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
    cod_doc: str = "05"
    motivo: str | None = None
    estado_sri: str = "PENDIENTE"
    direccion_comprador: str | None = None
    telefono_comprador: str | None = None
    pk_cliente: str | None = None
    estado_consolidacion: str | None = None
    impuestos: list[UpsertFacturaImpuestoDetalleInput] = field(default_factory=list)
    motivos: list[UpsertMotivoNotaDebitoInput] = field(default_factory=list)
    pagos: list[UpsertFacturaPagoInput] = field(default_factory=list)
    info_adicional: list[UpsertFacturaInfoAdicionalInput] = field(default_factory=list)

    @classmethod
    def from_payload(cls, data: dict[str, Any], empresa: int) -> "UpsertNotaDebitoInput":
        campos = dict(data)
        campos["empresa"] = empresa
        campos.setdefault("correo_comprador", None)  # el correo es opcional
        return build(
            cls,
            {
                **campos,
                "impuestos": [build(UpsertFacturaImpuestoDetalleInput, i) for i in campos.get("impuestos") or []],
                "motivos": [build(UpsertMotivoNotaDebitoInput, m) for m in campos.get("motivos") or []],
                "pagos": [build(UpsertFacturaPagoInput, p) for p in campos.get("pagos") or []],
                "info_adicional": [build(UpsertFacturaInfoAdicionalInput, i) for i in campos.get("info_adicional") or []],
            },
        )

    def _motivo_general(self) -> str:
        # La cabecera guarda un motivo general; si no viene se toma la razon del primer motivo.
        motivo = strip_or_none(self.motivo) or (self.motivos[0].razon.strip() if self.motivos else None)
        if not motivo:
            raise DomainValidationError("motivo es obligatorio")
        return motivo

    def to_domain(self, clave_acceso: str) -> NotaDebito:
        return NotaDebito(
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
            motivo=self._motivo_general(),
            estado_sri=EstadoSri(self.estado_sri.strip()),
            direccion_comprador=strip_or_none(self.direccion_comprador),
            telefono_comprador=strip_or_none(self.telefono_comprador),
            estado_consolidacion=strip_or_none(self.estado_consolidacion),
            pk_cliente=strip_or_none(self.pk_cliente),
            impuestos=[i.to_domain() for i in self.impuestos],
            motivos=[m.to_domain() for m in self.motivos],
            pagos=[p.to_domain() for p in self.pagos],
            info_adicional=[i.to_domain() for i in self.info_adicional],
        )
