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
from src.domain.emision.entities.componentes import (
    ImpuestoNotaDebito,
    InfoAdicional,
    MotivoNotaDebito,
    PagoDocumento,
)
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


@dataclass
class NotaDebito:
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
    direccion_comprador: str | None = None
    telefono_comprador: str | None = None
    mensaje_sri: str | None = None
    fecha_autorizacion: datetime | None = None
    estado_consolidacion: str | None = None
    xml_enviado: str | None = None
    xml_autorizado: str | None = None
    pk_cliente: str | None = None
    impuestos: list[ImpuestoNotaDebito] = field(default_factory=list)
    motivos: list[MotivoNotaDebito] = field(default_factory=list)
    pagos: list[PagoDocumento] = field(default_factory=list)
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

        validar_fecha(self.fecha_emision, "fecha_emision")
        validar_fecha(self.fecha_emision_doc_sustento, "fecha_emision_doc_sustento")
        validar_datetime_opcional(self.fecha_autorizacion, "fecha_autorizacion")
        if self.fecha_autorizacion is not None and self.fecha_autorizacion.date() < self.fecha_emision:
            raise DomainValidationError("fecha_autorizacion no puede ser anterior a fecha_emision.")

        validar_texto_obligatorio(self.razon_social_comprador, "razon_social_comprador", 300)
        validar_texto_obligatorio(self.motivo, "motivo", 300)
        validar_texto_opcional(self.direccion_comprador, "direccion_comprador", 300)
        validar_texto_opcional(self.telefono_comprador, "telefono_comprador", 20)
        validar_texto_opcional(self.estado_consolidacion, "estado_consolidacion", 200)
        validar_texto_opcional(self.pk_cliente, "pk_cliente", 500)

        validar_lista_instancias(self.impuestos, ImpuestoNotaDebito, "impuestos")
        validar_lista_instancias(self.motivos, MotivoNotaDebito, "motivos")
        validar_lista_instancias(self.pagos, PagoDocumento, "pagos")
        validar_lista_instancias(self.info_adicional, InfoAdicional, "info_adicional")

    def total_sin_impuestos(self):
        from decimal import Decimal

        return sum((Decimal(str(i.base_imponible.valor)) for i in self.impuestos), start=Decimal("0"))

    def total_impuestos(self):
        from decimal import Decimal

        return sum((Decimal(str(i.valor.valor)) for i in self.impuestos), start=Decimal("0"))

    def valor_total(self):
        return self.total_sin_impuestos() + self.total_impuestos()
