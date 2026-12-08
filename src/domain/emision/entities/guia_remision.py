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
from src.domain.emision.entities.componentes import DestinatarioGuiaRemision, InfoAdicional
from src.domain.emision.value_objects.contacto import CorreoElectronico, EstadoSri
from src.domain.emision.value_objects.identificadores import (
    Ambiente,
    ClaveAcceso,
    CodigoDocumento,
    Establecimiento,
    IdentificacionTributaria,
    PlacaVehicular,
    PuntoEmision,
    Secuencial,
    TipoEmision,
    TipoIdentificacion,
)


@dataclass
class GuiaRemision:
    id: int | None
    ambiente: Ambiente
    tipo_emision: TipoEmision
    empresa: int
    cod_doc: CodigoDocumento
    estab: Establecimiento
    pto_emi: PuntoEmision
    secuencial: Secuencial
    clave_acceso: ClaveAcceso
    dir_partida: str
    tipo_id_transportista: TipoIdentificacion
    razon_social_transportista: str
    ruc_transportista: IdentificacionTributaria  # cedula, RUC o pasaporte segun tipo_id_transportista
    correo_transportista: CorreoElectronico | None
    fecha_ini_transporte: date
    fecha_fin_transporte: date
    placa: PlacaVehicular
    estado_sri: EstadoSri
    direccion_transportista: str | None = None
    telefono_transportista: str | None = None
    pk_cliente: str | None = None
    mensaje_sri: str | None = None
    fecha_autorizacion: datetime | None = None
    estado_consolidacion: str | None = None
    xml_enviado: str | None = None
    xml_autorizado: str | None = None
    destinatarios: list[DestinatarioGuiaRemision] = field(default_factory=list)
    info_adicional: list[InfoAdicional] = field(default_factory=list)
    # La guia no guarda fecha de emision; solo se usa para construir la clave de acceso (primeros 8 digitos).
    fecha_emision: date | None = None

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
        validar_tipo(self.tipo_id_transportista, TipoIdentificacion, "tipo_id_transportista")
        validar_tipo(self.ruc_transportista, IdentificacionTributaria, "ruc_transportista")
        if self.correo_transportista is not None:
            validar_tipo(self.correo_transportista, CorreoElectronico, "correo_transportista")
        validar_tipo(self.placa, PlacaVehicular, "placa")
        validar_tipo(self.estado_sri, EstadoSri, "estado_sri")

        validar_fecha(self.fecha_ini_transporte, "fecha_ini_transporte")
        validar_fecha(self.fecha_fin_transporte, "fecha_fin_transporte")
        if self.fecha_fin_transporte < self.fecha_ini_transporte:
            raise DomainValidationError("fecha_fin_transporte no puede ser anterior a fecha_ini_transporte.")

        validar_datetime_opcional(self.fecha_autorizacion, "fecha_autorizacion")

        validar_texto_obligatorio(self.dir_partida, "dir_partida", 300)
        validar_texto_obligatorio(self.razon_social_transportista, "razon_social_transportista", 300)
        validar_texto_opcional(self.direccion_transportista, "direccion_transportista", 300)
        validar_texto_opcional(self.telefono_transportista, "telefono_transportista", 300)
        validar_texto_opcional(self.pk_cliente, "pk_cliente", 500)
        validar_texto_opcional(self.estado_consolidacion, "estado_consolidacion", 200)

        validar_lista_instancias(self.destinatarios, DestinatarioGuiaRemision, "destinatarios")
        validar_lista_instancias(self.info_adicional, InfoAdicional, "info_adicional")
