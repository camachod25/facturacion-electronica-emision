from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

from src.domain.emision.entities._totales import TotalesDetalleMixin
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
from src.domain.emision.entities.componentes import DetalleDocumento, InfoAdicional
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


@dataclass
class NotaCredito(TotalesDetalleMixin):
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
    tipo_id_comprador: TipoIdentificacion
    razon_social_comprador: str
    id_comprador: IdentificacionTributaria
    correo_comprador: CorreoElectronico | None
    cod_doc_modificado: CodigoDocumento
    num_doc_modificado: NumeroDocumentoSustento
    fecha_emision_doc_sustento: date
    motivo: str
    estado_sri: EstadoSri
    propina: MontoNoNegativo = field(default_factory=lambda: MontoNoNegativo(0))
    direccion_comprador: str | None = None
    telefono_comprador: str | None = None
    moneda: str | None = None
    mensaje_sri: str | None = None
    fecha_autorizacion: datetime | None = None
    estado_consolidacion: str | None = None
    xml_enviado: str | None = None
    xml_autorizado: str | None = None
    pk_cliente: str | None = None
    detalles: list[DetalleDocumento] = field(default_factory=list)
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
        validar_tipo(self.tipo_id_comprador, TipoIdentificacion, "tipo_id_comprador")
        validar_tipo(self.id_comprador, IdentificacionTributaria, "id_comprador")
        if self.correo_comprador is not None:
            validar_tipo(self.correo_comprador, CorreoElectronico, "correo_comprador")
        validar_tipo(self.cod_doc_modificado, CodigoDocumento, "cod_doc_modificado")
        validar_tipo(self.num_doc_modificado, NumeroDocumentoSustento, "num_doc_modificado")
        validar_tipo(self.estado_sri, EstadoSri, "estado_sri")
        validar_tipo(self.propina, MontoNoNegativo, "propina")

        validar_fecha(self.fecha_emision, "fecha_emision")
        validar_fecha(self.fecha_emision_doc_sustento, "fecha_emision_doc_sustento")
        validar_datetime_opcional(self.fecha_autorizacion, "fecha_autorizacion")
        if self.fecha_autorizacion is not None and self.fecha_autorizacion.date() < self.fecha_emision:
            raise DomainValidationError("fecha_autorizacion no puede ser anterior a fecha_emision.")

        validar_texto_obligatorio(self.razon_social_comprador, "razon_social_comprador", 300)
        validar_texto_obligatorio(self.motivo, "motivo", 300)
        validar_texto_opcional(self.direccion_comprador, "direccion_comprador", 300)
        validar_texto_opcional(self.telefono_comprador, "telefono_comprador", 20)
        validar_texto_opcional(self.moneda, "moneda", 15)
        validar_texto_opcional(self.estado_consolidacion, "estado_consolidacion", 200)
        validar_texto_opcional(self.pk_cliente, "pk_cliente", 500)

        validar_lista_instancias(self.detalles, DetalleDocumento, "detalles")
        validar_lista_instancias(self.info_adicional, InfoAdicional, "info_adicional")

    def valor_modificacion(self):
        """Total de la nota: base de los detalles mas los impuestos."""
        return self.total_sin_impuestos() + self.total_valor_impuestos()
