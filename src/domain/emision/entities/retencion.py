from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

from src.domain.errors.domain_errors import DomainValidationError
from src.domain.emision.entities._validaciones import (
    validar_datetime_opcional,
    validar_fecha,
    validar_id_entero_positivo,
    validar_lista_instancias,
    validar_texto_obligatorio,
    validar_texto_opcional,
    validar_tipo,
)
from src.domain.emision.entities.componentes import DocumentoSustentoRetencion, InfoAdicional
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
from src.domain.emision.value_objects.periodo_fiscal import PeriodoFiscalRetencion


@dataclass
class Retencion:
    id: int | None
    ambiente: Ambiente
    tipo_emision: TipoEmision
    empresa: int
    cod_doc: CodigoDocumento
    estab: Establecimiento
    pto_emi: PuntoEmision
    secuencial: Secuencial
    clave_acceso: ClaveAcceso
    fecha_emision: date
    tipo_id_sujeto_retenido: TipoIdentificacion
    razon_social_sujeto_retenido: str
    id_sujeto_retenido: IdentificacionTributaria
    correo_sujeto_retenido: CorreoElectronico | None
    periodo_fiscal: PeriodoFiscalRetencion
    estado_sri: EstadoSri
    tipo_sujeto_retenido: str | None = None
    tipo_rel: str | None = "SI"
    direccion_sujeto_retenido: str | None = None
    telefono_sujeto_retenido: str | None = None
    pk_cliente: str | None = None
    mensaje_sri: str | None = None
    fecha_autorizacion: datetime | None = None
    estado_consolidacion: str | None = None
    xml_enviado: str | None = None
    xml_autorizado: str | None = None
    docs_sustento: list[DocumentoSustentoRetencion] = field(default_factory=list)
    info_adicional: list[InfoAdicional] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.id is not None:
            validar_id_entero_positivo(self.id, "id")
        validar_id_entero_positivo(self.empresa, "empresa")

        validar_tipo(self.ambiente, Ambiente, "ambiente")
        validar_tipo(self.tipo_emision, TipoEmision, "tipo_emision")
        validar_tipo(self.cod_doc, CodigoDocumento, "cod_doc")
        validar_tipo(self.estab, Establecimiento, "estab")
        validar_tipo(self.pto_emi, PuntoEmision, "pto_emi")
        validar_tipo(self.secuencial, Secuencial, "secuencial")
        validar_tipo(self.clave_acceso, ClaveAcceso, "clave_acceso")
        validar_tipo(self.tipo_id_sujeto_retenido, TipoIdentificacion, "tipo_id_sujeto_retenido")
        validar_tipo(self.id_sujeto_retenido, IdentificacionTributaria, "id_sujeto_retenido")
        if self.correo_sujeto_retenido is not None:
            validar_tipo(self.correo_sujeto_retenido, CorreoElectronico, "correo_sujeto_retenido")
        validar_tipo(self.periodo_fiscal, PeriodoFiscalRetencion, "periodo_fiscal")
        validar_tipo(self.estado_sri, EstadoSri, "estado_sri")

        validar_fecha(self.fecha_emision, "fecha_emision")
        validar_datetime_opcional(self.fecha_autorizacion, "fecha_autorizacion")
        if self.fecha_autorizacion is not None and self.fecha_autorizacion.date() < self.fecha_emision:
            raise DomainValidationError("fecha_autorizacion no puede ser anterior a fecha_emision.")

        validar_texto_obligatorio(self.razon_social_sujeto_retenido, "razon_social_sujeto_retenido", 300)
        validar_texto_opcional(self.tipo_sujeto_retenido, "tipo_sujeto_retenido", 2)
        validar_texto_opcional(self.tipo_rel, "tipo_rel", 2)
        validar_texto_opcional(self.direccion_sujeto_retenido, "direccion_sujeto_retenido", 300)
        validar_texto_opcional(self.telefono_sujeto_retenido, "telefono_sujeto_retenido", 300)
        validar_texto_opcional(self.pk_cliente, "pk_cliente", 500)
        validar_texto_opcional(self.estado_consolidacion, "estado_consolidacion", 200)

        validar_lista_instancias(self.docs_sustento, DocumentoSustentoRetencion, "docs_sustento")
        validar_lista_instancias(self.info_adicional, InfoAdicional, "info_adicional")

    def total_retenido(self) -> float:
        return sum(r.valor_retenido.valor for d in self.docs_sustento for r in d.retenciones)
