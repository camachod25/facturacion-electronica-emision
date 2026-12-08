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
from src.domain.emision.entities._totales import TotalesDetalleMixin
from src.domain.emision.entities.componentes import DetalleDocumento, InfoAdicional, PagoDocumento, ReembolsoLiquidacion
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
from src.domain.emision.value_objects.montos import MontoNoNegativo


@dataclass
class Liquidacion(TotalesDetalleMixin):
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
    tipo_id_proveedor: TipoIdentificacion
    razon_social_proveedor: str
    id_proveedor: IdentificacionTributaria
    correo_proveedor: CorreoElectronico | None
    estado_sri: EstadoSri
    propina: MontoNoNegativo = field(default_factory=lambda: MontoNoNegativo(0))
    direccion_proveedor: str | None = None
    telefono_proveedor: str | None = None
    cod_doc_reembolso: int | None = None
    pk_cliente: str | None = None
    moneda: str | None = None
    mensaje_sri: str | None = None
    fecha_autorizacion: datetime | None = None
    estado_consolidacion: str | None = None
    xml_enviado: str | None = None
    xml_autorizado: str | None = None
    maquina_fiscal_marca: str | None = None
    maquina_fiscal_modelo: str | None = None
    maquina_fiscal_serie: str | None = None
    detalles: list[DetalleDocumento] = field(default_factory=list)
    pagos: list[PagoDocumento] = field(default_factory=list)
    info_adicional: list[InfoAdicional] = field(default_factory=list)
    reembolsos: list[ReembolsoLiquidacion] = field(default_factory=list)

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
        validar_tipo(self.tipo_id_proveedor, TipoIdentificacion, "tipo_id_proveedor")
        validar_tipo(self.id_proveedor, IdentificacionTributaria, "id_proveedor")
        if self.correo_proveedor is not None:
            validar_tipo(self.correo_proveedor, CorreoElectronico, "correo_proveedor")
        validar_tipo(self.estado_sri, EstadoSri, "estado_sri")
        validar_tipo(self.propina, MontoNoNegativo, "propina")

        validar_fecha(self.fecha_emision, "fecha_emision")
        validar_datetime_opcional(self.fecha_autorizacion, "fecha_autorizacion")
        if self.fecha_autorizacion is not None and self.fecha_autorizacion.date() < self.fecha_emision:
            raise DomainValidationError("fecha_autorizacion no puede ser anterior a fecha_emision.")

        validar_texto_obligatorio(self.razon_social_proveedor, "razon_social_proveedor", 300)
        validar_texto_opcional(self.direccion_proveedor, "direccion_proveedor", 300)
        validar_texto_opcional(self.telefono_proveedor, "telefono_proveedor", 300)
        validar_texto_opcional(self.pk_cliente, "pk_cliente", 500)
        validar_texto_opcional(self.moneda, "moneda", 15)
        validar_texto_opcional(self.estado_consolidacion, "estado_consolidacion", 200)
        validar_texto_opcional(self.maquina_fiscal_marca, "maquina_fiscal_marca", 100)
        validar_texto_opcional(self.maquina_fiscal_modelo, "maquina_fiscal_modelo", 100)
        validar_texto_opcional(self.maquina_fiscal_serie, "maquina_fiscal_serie", 30)

        if self.cod_doc_reembolso is not None and (
            not isinstance(self.cod_doc_reembolso, int) or self.cod_doc_reembolso <= 0
        ):
            raise DomainValidationError("cod_doc_reembolso debe ser entero mayor a cero.")

        validar_lista_instancias(self.detalles, DetalleDocumento, "detalles")
        validar_lista_instancias(self.pagos, PagoDocumento, "pagos")
        validar_lista_instancias(self.info_adicional, InfoAdicional, "info_adicional")
        validar_lista_instancias(self.reembolsos, ReembolsoLiquidacion, "reembolsos")
        if self.requiere_reembolsos() and not self.reembolsos:
            raise DomainValidationError("reembolsos es obligatorio cuando cod_doc_reembolso es 41")

    def requiere_reembolsos(self) -> bool:
        return self.cod_doc_reembolso == 41

    def importe_total(self):
        from decimal import Decimal

        return self.total_sin_impuestos() + self.total_valor_impuestos() + Decimal(str(self.propina.valor))

    def total_base_reembolso(self):
        from decimal import Decimal

        return sum(
            (Decimal(str(i.base_imponible.valor)) for r in self.reembolsos for i in r.impuestos), start=Decimal("0")
        )

    def total_impuesto_reembolso(self):
        from decimal import Decimal

        return sum((Decimal(str(i.impuesto.valor)) for r in self.reembolsos for i in r.impuestos), start=Decimal("0"))
