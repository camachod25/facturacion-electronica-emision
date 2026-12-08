from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from src.domain.errors.domain_errors import DomainValidationError
from src.domain.emision.value_objects.identificadores import (
    CodigoCatalogo,
    CodigoRetencion,
    IdentificacionTributaria,
    NumeroAutorizacion,
    NumeroDocumentoSustento,
    TipoIdentificacion,
)
from src.domain.emision.value_objects.montos import (
    CantidadPositiva,
    MontoNoNegativo,
    PorcentajeRetencion,
    TarifaNoNegativa,
)


@dataclass(frozen=True)
class InfoAdicional:
    nombre: str
    valor: str

    def __post_init__(self) -> None:
        _validar_texto(self.nombre, "nombre", 300)
        _validar_texto(self.valor, "valor", 300)


@dataclass(frozen=True)
class ImpuestoDetalle:
    codigo: int
    codigo_porcentaje: int
    tarifa: TarifaNoNegativa
    base_imponible: MontoNoNegativo
    valor: MontoNoNegativo

    def __post_init__(self) -> None:
        if not isinstance(self.codigo, int) or self.codigo <= 0:
            raise DomainValidationError("codigo debe ser entero mayor a cero.")
        if not isinstance(self.codigo_porcentaje, int) or self.codigo_porcentaje < 0:
            raise DomainValidationError("codigo_porcentaje debe ser entero mayor o igual a cero.")
        _validar_tipo(self.tarifa, TarifaNoNegativa, "tarifa")
        _validar_tipo(self.base_imponible, MontoNoNegativo, "base_imponible")
        _validar_tipo(self.valor, MontoNoNegativo, "valor")


@dataclass(frozen=True)
class DetalleDocumento:
    codigo_principal: str
    codigo_auxiliar: str | None
    descripcion: str
    cantidad: CantidadPositiva
    precio_unitario: MontoNoNegativo
    descuento: MontoNoNegativo
    precio_total_sin_impuestos: MontoNoNegativo
    impuestos: list[ImpuestoDetalle] = field(default_factory=list)
    detalles_adicionales: list[InfoAdicional] = field(default_factory=list)

    def __post_init__(self) -> None:
        _validar_texto(self.codigo_principal, "codigo_principal", 25)
        if self.codigo_auxiliar is not None:
            _validar_texto(self.codigo_auxiliar, "codigo_auxiliar", 25)
        _validar_texto(self.descripcion, "descripcion", 300)
        _validar_tipo(self.cantidad, CantidadPositiva, "cantidad")
        _validar_tipo(self.precio_unitario, MontoNoNegativo, "precio_unitario")
        _validar_tipo(self.descuento, MontoNoNegativo, "descuento")
        _validar_tipo(self.precio_total_sin_impuestos, MontoNoNegativo, "precio_total_sin_impuestos")
        _validar_lista_instancias(self.impuestos, ImpuestoDetalle, "impuestos")
        _validar_lista_instancias(self.detalles_adicionales, InfoAdicional, "detalles_adicionales")


@dataclass(frozen=True)
class PagoDocumento:
    forma_pago: CodigoCatalogo
    total: MontoNoNegativo
    plazo: int | None = None
    unidad_tiempo: str | None = None

    def __post_init__(self) -> None:
        _validar_tipo(self.forma_pago, CodigoCatalogo, "forma_pago")
        _validar_tipo(self.total, MontoNoNegativo, "total")

        if self.plazo is not None and (not isinstance(self.plazo, int) or self.plazo < 0):
            raise DomainValidationError("plazo debe ser entero mayor o igual a cero.")

        if self.unidad_tiempo is not None:
            _validar_texto(self.unidad_tiempo, "unidad_tiempo", 10)


@dataclass(frozen=True)
class RetencionFacturaDetalle:
    codigo: int
    tarifa: TarifaNoNegativa
    valor: MontoNoNegativo
    codigo_porcentaje: str

    def __post_init__(self) -> None:
        if not isinstance(self.codigo, int) or self.codigo <= 0:
            raise DomainValidationError("codigo debe ser entero mayor a cero.")
        _validar_tipo(self.tarifa, TarifaNoNegativa, "tarifa")
        _validar_tipo(self.valor, MontoNoNegativo, "valor")
        _validar_texto(self.codigo_porcentaje, "codigo_porcentaje", 10)


# Mismo contenido que ImpuestoDetalle: la nota de debito lleva los impuestos a nivel de documento.
ImpuestoNotaDebito = ImpuestoDetalle


@dataclass(frozen=True)
class ImpuestoReembolso:
    codigo: int
    codigo_porcentaje: int
    tarifa: TarifaNoNegativa
    base_imponible: MontoNoNegativo
    impuesto: MontoNoNegativo

    def __post_init__(self) -> None:
        if not isinstance(self.codigo, int) or self.codigo <= 0:
            raise DomainValidationError("codigo debe ser entero mayor a cero.")
        if not isinstance(self.codigo_porcentaje, int) or self.codigo_porcentaje < 0:
            raise DomainValidationError("codigo_porcentaje debe ser entero mayor o igual a cero.")
        _validar_tipo(self.tarifa, TarifaNoNegativa, "tarifa")
        _validar_tipo(self.base_imponible, MontoNoNegativo, "base_imponible")
        _validar_tipo(self.impuesto, MontoNoNegativo, "impuesto")


@dataclass(frozen=True)
class ReembolsoLiquidacion:
    """Documento de reembolso de gastos incluido en una liquidacion de compra (cod_doc_reembolso 41)."""

    tipo_id_proveedor: str
    id_proveedor: str
    cod_pais_pago_proveedor: str
    tipo_proveedor: str
    cod_doc_reembolso: str
    estab_doc_reembolso: str
    pto_emi_reembolso: str
    secuencial_reembolso: str
    fecha_emision_reembolso: date
    num_autorizacion_reembolso: str
    impuestos: list[ImpuestoReembolso] = field(default_factory=list)

    def __post_init__(self) -> None:
        _validar_texto(self.tipo_id_proveedor, "tipo_id_proveedor", 2)
        _validar_texto(self.id_proveedor, "id_proveedor", 20)
        _validar_texto(self.cod_pais_pago_proveedor, "cod_pais_pago_proveedor", 3)
        _validar_texto(self.tipo_proveedor, "tipo_proveedor", 2)
        _validar_texto(self.cod_doc_reembolso, "cod_doc_reembolso", 2)
        _validar_texto(self.estab_doc_reembolso, "estab_doc_reembolso", 3)
        _validar_texto(self.pto_emi_reembolso, "pto_emi_reembolso", 3)
        _validar_texto(self.secuencial_reembolso, "secuencial_reembolso", 9)
        _validar_texto(self.num_autorizacion_reembolso, "num_autorizacion_reembolso", 49)
        if not isinstance(self.fecha_emision_reembolso, date):
            raise DomainValidationError("fecha_emision_reembolso debe ser date.")
        _validar_lista_instancias(self.impuestos, ImpuestoReembolso, "impuestos")


@dataclass(frozen=True)
class MotivoNotaDebito:
    razon: str
    valor: MontoNoNegativo

    def __post_init__(self) -> None:
        _validar_texto(self.razon, "razon", 300)
        _validar_tipo(self.valor, MontoNoNegativo, "valor")


@dataclass(frozen=True)
class DetalleDestinatarioGuia:
    codigo_interno: str
    codigo_adicional: str | None
    descripcion: str
    cantidad: CantidadPositiva
    detalles_adicionales: list[InfoAdicional] = field(default_factory=list)

    def __post_init__(self) -> None:
        _validar_texto(self.codigo_interno, "codigo_interno", 25)
        if self.codigo_adicional is not None:
            _validar_texto(self.codigo_adicional, "codigo_adicional", 25)
        _validar_texto(self.descripcion, "descripcion", 300)
        _validar_tipo(self.cantidad, CantidadPositiva, "cantidad")
        _validar_lista_instancias(self.detalles_adicionales, InfoAdicional, "detalles_adicionales")


@dataclass(frozen=True)
class DestinatarioGuiaRemision:
    id_destinatario: IdentificacionTributaria   # identificacion (cedula/RUC/pasaporte) del destinatario
    razon_social_destinatario: str
    dir_destinatario: str
    motivo_traslado: str
    doc_aduanero_unico: str | None = None
    cod_estab_destino: str | None = None
    ruta: str | None = None
    cod_doc_sustento: CodigoCatalogo | None = None
    num_doc_sustento: NumeroDocumentoSustento | None = None
    num_aut_doc_sustento: NumeroAutorizacion | None = None
    fecha_emision_doc_sustento: date | None = None
    detalles: list[DetalleDestinatarioGuia] = field(default_factory=list)

    def __post_init__(self) -> None:
        _validar_tipo(self.id_destinatario, IdentificacionTributaria, "id_destinatario")
        _validar_texto(self.razon_social_destinatario, "razon_social_destinatario", 300)
        _validar_texto(self.dir_destinatario, "dir_destinatario", 300)
        _validar_texto(self.motivo_traslado, "motivo_traslado", 300)

        if self.doc_aduanero_unico is not None:
            _validar_texto(self.doc_aduanero_unico, "doc_aduanero_unico", 20)
        if self.cod_estab_destino is not None:
            _validar_texto(self.cod_estab_destino, "cod_estab_destino", 3)
        if self.ruta is not None:
            _validar_texto(self.ruta, "ruta", 300)

        if self.cod_doc_sustento is not None:
            _validar_tipo(self.cod_doc_sustento, CodigoCatalogo, "cod_doc_sustento")
        if self.num_doc_sustento is not None:
            _validar_tipo(self.num_doc_sustento, NumeroDocumentoSustento, "num_doc_sustento")
        if self.num_aut_doc_sustento is not None:
            _validar_tipo(self.num_aut_doc_sustento, NumeroAutorizacion, "num_aut_doc_sustento")
        if self.fecha_emision_doc_sustento is not None and not isinstance(self.fecha_emision_doc_sustento, date):
            raise DomainValidationError("fecha_emision_doc_sustento debe ser date.")

        _validar_lista_instancias(self.detalles, DetalleDestinatarioGuia, "detalles")


@dataclass(frozen=True)
class RetencionDocumentoSustento:
    codigo: int
    codigo_retencion: CodigoRetencion
    base_imponible: MontoNoNegativo
    porcentaje_retener: PorcentajeRetencion
    valor_retenido: MontoNoNegativo
    fecha_pago_div: date | None = None
    im_renta_soc: MontoNoNegativo | None = None
    ejer_fis_ut_div: int | None = None
    num_caj_ban: int | None = None
    prec_caj_ban: MontoNoNegativo | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.codigo, int) or self.codigo <= 0:
            raise DomainValidationError("codigo debe ser entero mayor a cero.")
        _validar_tipo(self.codigo_retencion, CodigoRetencion, "codigo_retencion")
        _validar_tipo(self.base_imponible, MontoNoNegativo, "base_imponible")
        _validar_tipo(self.porcentaje_retener, PorcentajeRetencion, "porcentaje_retener")
        _validar_tipo(self.valor_retenido, MontoNoNegativo, "valor_retenido")

        if self.fecha_pago_div is not None and not isinstance(self.fecha_pago_div, date):
            raise DomainValidationError("fecha_pago_div debe ser date.")
        if self.im_renta_soc is not None:
            _validar_tipo(self.im_renta_soc, MontoNoNegativo, "im_renta_soc")
        if self.ejer_fis_ut_div is not None and (not isinstance(self.ejer_fis_ut_div, int) or self.ejer_fis_ut_div < 0):
            raise DomainValidationError("ejer_fis_ut_div debe ser entero mayor o igual a cero.")
        if self.num_caj_ban is not None and (not isinstance(self.num_caj_ban, int) or self.num_caj_ban < 0):
            raise DomainValidationError("num_caj_ban debe ser entero mayor o igual a cero.")
        if self.prec_caj_ban is not None:
            _validar_tipo(self.prec_caj_ban, MontoNoNegativo, "prec_caj_ban")


@dataclass(frozen=True)
class DocumentoSustentoRetencion:
    cod_sustento: CodigoCatalogo
    num_doc_sustento: NumeroDocumentoSustento
    fecha_emision_doc_sustento: date
    fecha_registro_fiscal: date | None
    num_aut_doc_sustento: NumeroAutorizacion
    pago_ext_loc: CodigoCatalogo
    tipo_regi: CodigoCatalogo | None
    pago_efec_pago: CodigoCatalogo | None
    aplic_conv_dob_trib: CodigoCatalogo | None
    pag_ext_suj_ret_nor_leg: CodigoCatalogo | None
    pago_reg_fis: CodigoCatalogo | None
    cod_doc_sustento: CodigoCatalogo
    retenciones: list[RetencionDocumentoSustento] = field(default_factory=list)
    impuestos: list[ImpuestoDetalle] = field(default_factory=list)       # impuestos del documento sustento
    pagos: list[PagoDocumento] = field(default_factory=list)
    reembolsos: list[ReembolsoLiquidacion] = field(default_factory=list)  # solo si cod_doc_sustento es 41

    def requiere_reembolsos(self) -> bool:
        return self.cod_doc_sustento.valor == "41"

    def total_sin_impuestos(self) -> float:
        return sum(i.base_imponible.valor for i in self.impuestos)

    def total_impuestos(self) -> float:
        return sum(i.valor.valor for i in self.impuestos)

    def importe_total(self) -> float:
        return self.total_sin_impuestos() + self.total_impuestos()

    def __post_init__(self) -> None:
        _validar_tipo(self.cod_sustento, CodigoCatalogo, "cod_sustento")
        _validar_tipo(self.num_doc_sustento, NumeroDocumentoSustento, "num_doc_sustento")
        _validar_tipo(self.num_aut_doc_sustento, NumeroAutorizacion, "num_aut_doc_sustento")
        _validar_tipo(self.pago_ext_loc, CodigoCatalogo, "pago_ext_loc")
        _validar_tipo(self.cod_doc_sustento, CodigoCatalogo, "cod_doc_sustento")

        if not isinstance(self.fecha_emision_doc_sustento, date):
            raise DomainValidationError("fecha_emision_doc_sustento debe ser date.")
        if self.fecha_registro_fiscal is not None and not isinstance(self.fecha_registro_fiscal, date):
            raise DomainValidationError("fecha_registro_fiscal debe ser date.")

        _validar_opcional_tipo(self.tipo_regi, CodigoCatalogo, "tipo_regi")
        _validar_opcional_tipo(self.pago_efec_pago, CodigoCatalogo, "pago_efec_pago")
        _validar_opcional_tipo(self.aplic_conv_dob_trib, CodigoCatalogo, "aplic_conv_dob_trib")
        _validar_opcional_tipo(self.pag_ext_suj_ret_nor_leg, CodigoCatalogo, "pag_ext_suj_ret_nor_leg")
        _validar_opcional_tipo(self.pago_reg_fis, CodigoCatalogo, "pago_reg_fis")

        _validar_lista_instancias(self.retenciones, RetencionDocumentoSustento, "retenciones")
        _validar_lista_instancias(self.impuestos, ImpuestoDetalle, "impuestos")
        _validar_lista_instancias(self.pagos, PagoDocumento, "pagos")
        _validar_lista_instancias(self.reembolsos, ReembolsoLiquidacion, "reembolsos")
        if self.requiere_reembolsos() and not self.reembolsos:
            raise DomainValidationError("reembolsos es obligatorio cuando cod_doc_sustento es 41")


def _validar_texto(valor: str, campo: str, max_len: int) -> None:
    if not isinstance(valor, str) or not valor.strip():
        raise DomainValidationError(f"{campo} es obligatorio.")
    if len(valor.strip()) > max_len:
        raise DomainValidationError(f"{campo} excede la longitud maxima de {max_len}.")


def _validar_tipo(valor: object, tipo_esperado: type, campo: str) -> None:
    if not isinstance(valor, tipo_esperado):
        raise DomainValidationError(f"{campo} debe ser de tipo {tipo_esperado.__name__}.")


def _validar_opcional_tipo(valor: object | None, tipo_esperado: type, campo: str) -> None:
    if valor is not None and not isinstance(valor, tipo_esperado):
        raise DomainValidationError(f"{campo} debe ser de tipo {tipo_esperado.__name__} o None.")


def _validar_lista_instancias(lista: object, tipo_esperado: type, campo: str) -> None:
    if not isinstance(lista, list):
        raise DomainValidationError(f"{campo} debe ser una lista.")
    for item in lista:
        if not isinstance(item, tipo_esperado):
            raise DomainValidationError(
                f"Todos los elementos de {campo} deben ser de tipo {tipo_esperado.__name__}."
            )
