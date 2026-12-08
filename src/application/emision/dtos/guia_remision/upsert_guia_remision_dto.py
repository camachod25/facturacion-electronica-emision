from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.application.emision.dtos.factura.upsert_factura_dto import (
    UpsertFacturaDetalleAdicionalInput,
    UpsertFacturaInfoAdicionalInput,
)
from src.application.emision.dtos.parsing import build, coerce_float, coerce_int, parse_date, strip_or_none
from src.domain.emision.entities.componentes import DestinatarioGuiaRemision, DetalleDestinatarioGuia
from src.domain.emision.entities.guia_remision import GuiaRemision
from src.domain.emision.value_objects.contacto import CorreoElectronico, EstadoSri
from src.domain.emision.value_objects.identificadores import (
    Ambiente,
    ClaveAcceso,
    CodigoCatalogo,
    CodigoDocumento,
    Establecimiento,
    IdentificacionTributaria,
    NumeroAutorizacion,
    NumeroDocumentoSustento,
    PlacaVehicular,
    PuntoEmision,
    Secuencial,
    TipoEmision,
    TipoIdentificacion,
)
from src.domain.emision.value_objects.montos import CantidadPositiva


@dataclass(frozen=True)
class UpsertDetalleDestinatarioInput:
    codigo_interno: str
    descripcion: str
    cantidad: int | float | str
    codigo_adicional: str | None = None
    detalles_adicionales: list[UpsertFacturaDetalleAdicionalInput] = field(default_factory=list)

    def to_domain(self) -> DetalleDestinatarioGuia:
        return DetalleDestinatarioGuia(
            codigo_interno=self.codigo_interno.strip(),
            codigo_adicional=strip_or_none(self.codigo_adicional),
            descripcion=self.descripcion.strip(),
            cantidad=CantidadPositiva(coerce_float(self.cantidad, "cantidad")),
            detalles_adicionales=[a.to_domain() for a in self.detalles_adicionales],
        )


def _opcional(valor) -> str | None:
    return strip_or_none(str(valor)) if valor is not None else None


@dataclass(frozen=True)
class UpsertDestinatarioInput:
    id_destinatario: str
    razon_social_destinatario: str
    dir_destinatario: str
    motivo_traslado: str
    doc_aduanero_unico: str | None = None
    cod_estab_destino: str | None = None
    ruta: str | None = None
    cod_doc_sustento: str | None = None
    num_doc_sustento: str | None = None
    num_aut_doc_sustento: str | None = None
    fecha_emision_doc_sustento: str | None = None
    detalles: list[UpsertDetalleDestinatarioInput] = field(default_factory=list)

    @classmethod
    def from_payload(cls, d: dict[str, Any]) -> "UpsertDestinatarioInput":
        detalles = []
        for det in d.get("detalles") or []:
            det = dict(det)
            det["detalles_adicionales"] = [
                build(UpsertFacturaDetalleAdicionalInput, a) for a in det.get("detalles_adicionales") or []
            ]
            detalles.append(build(UpsertDetalleDestinatarioInput, det))
        return build(cls, {**d, "detalles": detalles})

    def to_domain(self) -> DestinatarioGuiaRemision:
        cod_doc, num_doc, num_aut = (
            _opcional(self.cod_doc_sustento), _opcional(self.num_doc_sustento), _opcional(self.num_aut_doc_sustento)
        )
        fecha = _opcional(self.fecha_emision_doc_sustento)
        return DestinatarioGuiaRemision(
            id_destinatario=IdentificacionTributaria(str(self.id_destinatario).strip()),
            razon_social_destinatario=self.razon_social_destinatario.strip(),
            dir_destinatario=self.dir_destinatario.strip(),
            motivo_traslado=self.motivo_traslado.strip(),
            doc_aduanero_unico=_opcional(self.doc_aduanero_unico),
            cod_estab_destino=_opcional(self.cod_estab_destino),
            ruta=_opcional(self.ruta),
            cod_doc_sustento=CodigoCatalogo(cod_doc) if cod_doc else None,
            num_doc_sustento=NumeroDocumentoSustento(num_doc) if num_doc else None,
            num_aut_doc_sustento=NumeroAutorizacion(num_aut) if num_aut else None,
            fecha_emision_doc_sustento=parse_date(fecha, "fecha_emision_doc_sustento") if fecha else None,
            detalles=[d.to_domain() for d in self.detalles],
        )


@dataclass(frozen=True)
class UpsertGuiaRemisionInput:
    ambiente: int | str
    tipo_emision: int | str
    empresa: int | str
    fecha_emision: str                 # solo para la clave de acceso: la guia no la guarda
    estab: str
    pto_emi: str
    secuencial: str
    dir_partida: str
    tipo_id_transportista: str
    razon_social_transportista: str
    ruc_transportista: str
    correo_transportista: str | None
    fecha_ini_transporte: str
    fecha_fin_transporte: str
    placa: str
    cod_doc: str = "06"
    estado_sri: str = "PENDIENTE"
    direccion_transportista: str | None = None
    telefono_transportista: str | None = None
    pk_cliente: str | None = None
    estado_consolidacion: str | None = None
    destinatarios: list[UpsertDestinatarioInput] = field(default_factory=list)
    info_adicional: list[UpsertFacturaInfoAdicionalInput] = field(default_factory=list)

    @classmethod
    def from_payload(cls, data: dict[str, Any], empresa: int) -> "UpsertGuiaRemisionInput":
        campos = dict(data)
        campos["empresa"] = empresa
        campos.setdefault("correo_transportista", None)  # el correo es opcional
        return build(
            cls,
            {
                **campos,
                "destinatarios": [UpsertDestinatarioInput.from_payload(d) for d in campos.get("destinatarios") or []],
                "info_adicional": [build(UpsertFacturaInfoAdicionalInput, i) for i in campos.get("info_adicional") or []],
            },
        )

    def to_domain(self, clave_acceso: str) -> GuiaRemision:
        from src.domain.errors.domain_errors import DomainValidationError

        if not self.destinatarios:
            raise DomainValidationError("destinatarios es obligatorio")
        return GuiaRemision(
            id=None,
            ambiente=Ambiente(coerce_int(self.ambiente, "ambiente")),
            tipo_emision=TipoEmision(coerce_int(self.tipo_emision, "tipo_emision")),
            empresa=coerce_int(self.empresa, "empresa"),
            cod_doc=CodigoDocumento(self.cod_doc.strip()),
            estab=Establecimiento(self.estab.strip()),
            pto_emi=PuntoEmision(self.pto_emi.strip()),
            secuencial=Secuencial(self.secuencial.strip()),
            clave_acceso=ClaveAcceso(clave_acceso),
            dir_partida=self.dir_partida.strip(),
            tipo_id_transportista=TipoIdentificacion(self.tipo_id_transportista.strip()),
            razon_social_transportista=self.razon_social_transportista.strip(),
            ruc_transportista=IdentificacionTributaria(self.ruc_transportista.strip()),
            correo_transportista=CorreoElectronico(correo) if (correo := strip_or_none(self.correo_transportista)) else None,
            fecha_ini_transporte=parse_date(self.fecha_ini_transporte, "fecha_ini_transporte"),
            fecha_fin_transporte=parse_date(self.fecha_fin_transporte, "fecha_fin_transporte"),
            placa=PlacaVehicular(self.placa.strip()),
            estado_sri=EstadoSri(self.estado_sri.strip()),
            direccion_transportista=strip_or_none(self.direccion_transportista),
            telefono_transportista=strip_or_none(self.telefono_transportista),
            pk_cliente=strip_or_none(self.pk_cliente),
            estado_consolidacion=strip_or_none(self.estado_consolidacion),
            destinatarios=[d.to_domain() for d in self.destinatarios],
            info_adicional=[i.to_domain() for i in self.info_adicional],
            fecha_emision=parse_date(self.fecha_emision, "fecha_emision"),
        )
