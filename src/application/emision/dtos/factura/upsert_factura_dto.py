from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from src.application.emision.dtos.parsing import (
    build as _build,
    coerce_float as _coerce_float,
    coerce_int as _coerce_int,
    coerce_optional_int as _coerce_optional_int,
    isoformat_or_none as _isoformat_or_none,
    parse_date as _parse_date,
    parse_optional_datetime as _parse_optional_datetime,
    strip_or_none as _strip_or_none,
)
from src.domain.emision.entities.componentes import (
    DetalleDocumento,
    ImpuestoDetalle,
    InfoAdicional,
    PagoDocumento,
    RetencionFacturaDetalle,
)
from src.domain.emision.entities.factura import Factura
from src.domain.emision.value_objects.contacto import CorreoElectronico, EstadoSri
from src.domain.emision.value_objects.identificadores import (
    Ambiente,
    ClaveAcceso,
    CodigoCatalogo,
    CodigoDocumento,
    Establecimiento,
    IdentificacionTributaria,
    PuntoEmision,
    Secuencial,
    TipoEmision,
    TipoIdentificacion,
)
from src.domain.emision.value_objects.montos import (
    CantidadPositiva,
    MontoNoNegativo,
    TarifaNoNegativa,
)
from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class UpsertFacturaImpuestoDetalleInput:
    codigo: int | str
    codigo_porcentaje: int | str
    tarifa: int | float | str
    base_imponible: int | float | str
    valor: int | float | str

    def to_domain(self) -> ImpuestoDetalle:
        return ImpuestoDetalle(
            codigo=_coerce_int(self.codigo, "codigo"),
            codigo_porcentaje=_coerce_int(self.codigo_porcentaje, "codigo_porcentaje"),
            tarifa=TarifaNoNegativa(_coerce_float(self.tarifa, "tarifa")),
            base_imponible=MontoNoNegativo(_coerce_float(self.base_imponible, "base_imponible")),
            valor=MontoNoNegativo(_coerce_float(self.valor, "valor")),
        )

    def to_payload(self) -> dict[str, Any]:
        return {
            "codigo": _coerce_int(self.codigo, "codigo"),
            "codigo_porcentaje": _coerce_int(self.codigo_porcentaje, "codigo_porcentaje"),
            "tarifa": _coerce_float(self.tarifa, "tarifa"),
            "base_imponible": _coerce_float(self.base_imponible, "base_imponible"),
            "valor": _coerce_float(self.valor, "valor"),
        }


@dataclass(frozen=True)
class UpsertFacturaDetalleAdicionalInput:
    nombre: str
    valor: str

    def to_domain(self) -> InfoAdicional:
        return InfoAdicional(nombre=self.nombre, valor=self.valor)

    def to_payload(self) -> dict[str, str]:
        return {
            "nombre": self.nombre.strip(),
            "valor": self.valor.strip(),
        }


@dataclass(frozen=True)
class UpsertFacturaDetalleInput:
    codigo_principal: str
    descripcion: str
    cantidad: int | float | str
    precio_unitario: int | float | str
    descuento: int | float | str
    precio_total_sin_impuestos: int | float | str
    codigo_auxiliar: str | None = None
    impuestos: list[UpsertFacturaImpuestoDetalleInput] = field(default_factory=list)
    detalles_adicionales: list[UpsertFacturaDetalleAdicionalInput] = field(default_factory=list)

    def to_domain(self) -> DetalleDocumento:
        return DetalleDocumento(
            codigo_principal=self.codigo_principal,
            codigo_auxiliar=_strip_or_none(self.codigo_auxiliar),
            descripcion=self.descripcion,
            cantidad=CantidadPositiva(_coerce_float(self.cantidad, "cantidad")),
            precio_unitario=MontoNoNegativo(_coerce_float(self.precio_unitario, "precio_unitario")),
            descuento=MontoNoNegativo(_coerce_float(self.descuento, "descuento")),
            precio_total_sin_impuestos=MontoNoNegativo(
                _coerce_float(self.precio_total_sin_impuestos, "precio_total_sin_impuestos")
            ),
            impuestos=[impuesto.to_domain() for impuesto in self.impuestos],
            detalles_adicionales=[d.to_domain() for d in self.detalles_adicionales],
        )

    def to_payload(self) -> dict[str, Any]:
        return {
            "codigo_principal": self.codigo_principal.strip(),
            "codigo_auxiliar": _strip_or_none(self.codigo_auxiliar),
            "descripcion": self.descripcion.strip(),
            "cantidad": _coerce_float(self.cantidad, "cantidad"),
            "precio_unitario": _coerce_float(self.precio_unitario, "precio_unitario"),
            "descuento": _coerce_float(self.descuento, "descuento"),
            "precio_total_sin_impuestos": _coerce_float(
                self.precio_total_sin_impuestos, "precio_total_sin_impuestos"
            ),
            "impuestos": [impuesto.to_payload() for impuesto in self.impuestos],
            "detalles_adicionales": [
                detalle_adicional.to_payload() for detalle_adicional in self.detalles_adicionales
            ],
        }


@dataclass(frozen=True)
class UpsertFacturaPagoInput:
    forma_pago: str
    total: int | float | str
    plazo: int | str | None = None
    unidad_tiempo: str | None = None

    def to_domain(self) -> PagoDocumento:
        return PagoDocumento(
            forma_pago=CodigoCatalogo(self.forma_pago),
            total=MontoNoNegativo(_coerce_float(self.total, "total")),
            plazo=_coerce_optional_int(self.plazo, "plazo"),
            unidad_tiempo=_strip_or_none(self.unidad_tiempo),
        )

    def to_payload(self) -> dict[str, Any]:
        return {
            "forma_pago": self.forma_pago.strip(),
            "total": _coerce_float(self.total, "total"),
            "plazo": _coerce_optional_int(self.plazo, "plazo"),
            "unidad_tiempo": _strip_or_none(self.unidad_tiempo),
        }


@dataclass(frozen=True)
class UpsertFacturaRetencionInput:
    codigo: int | str
    codigo_porcentaje: str
    tarifa: int | float | str
    valor: int | float | str

    def to_domain(self) -> RetencionFacturaDetalle:
        return RetencionFacturaDetalle(
            codigo=_coerce_int(self.codigo, "codigo"),
            codigo_porcentaje=self.codigo_porcentaje.strip(),
            tarifa=TarifaNoNegativa(_coerce_float(self.tarifa, "tarifa")),
            valor=MontoNoNegativo(_coerce_float(self.valor, "valor")),
        )

    def to_payload(self) -> dict[str, Any]:
        return {
            "codigo": _coerce_int(self.codigo, "codigo"),
            "codigo_porcentaje": self.codigo_porcentaje.strip(),
            "tarifa": _coerce_float(self.tarifa, "tarifa"),
            "valor": _coerce_float(self.valor, "valor"),
        }


@dataclass(frozen=True)
class UpsertFacturaInfoAdicionalInput:
    nombre: str
    valor: str

    def to_domain(self) -> InfoAdicional:
        return InfoAdicional(nombre=self.nombre, valor=self.valor)

    def to_payload(self) -> dict[str, str]:
        return {
            "nombre": self.nombre.strip(),
            "valor": self.valor.strip(),
        }


@dataclass(frozen=True)
class UpsertFacturaInput:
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
    id: int | None = None
    estado_sri: str = "PENDIENTE"
    cod_doc: str = "01"
    direccion_comprador: str | None = None
    telefono_comprador: str | None = None
    pk_cliente: str | None = None
    propina: int | float | str = 0
    moneda: str | None = None
    mensaje_sri: str | None = None
    fecha_autorizacion: str | None = None
    estado_consolidacion: str | None = None
    xml_enviado: str | None = None
    xml_autorizado: str | None = None
    guia_remision: str | None = None
    detalles: list[UpsertFacturaDetalleInput] = field(default_factory=list)
    pagos: list[UpsertFacturaPagoInput] = field(default_factory=list)
    retenciones: list[UpsertFacturaRetencionInput] = field(default_factory=list)
    info_adicional: list[UpsertFacturaInfoAdicionalInput] = field(default_factory=list)

    @classmethod
    def from_payload(cls, data: dict[str, Any], empresa: int) -> "UpsertFacturaInput":
        """Construye el input desde el JSON de /recibir (acepta `precio_total_sin_impuesto` del API anterior)."""
        campos = dict(data)
        campos["empresa"] = empresa
        campos.setdefault("correo_comprador", None)  # el correo del comprador es opcional
        for ignorado in ("alias_establecimiento", "dir_establecimiento", "info_adicional_punto_emision"):
            campos.pop(ignorado, None)

        detalles = []
        for d in campos.pop("detalles", None) or []:
            d = dict(d)
            if "precio_total_sin_impuestos" not in d:
                d["precio_total_sin_impuestos"] = d.pop("precio_total_sin_impuesto", None)
            d.pop("precio_total_sin_impuesto", None)
            d.setdefault("descuento", 0)
            d["impuestos"] = [_build(UpsertFacturaImpuestoDetalleInput, i) for i in d.get("impuestos") or []]
            d["detalles_adicionales"] = [
                _build(UpsertFacturaDetalleAdicionalInput, a) for a in d.get("detalles_adicionales") or []
            ]
            detalles.append(_build(UpsertFacturaDetalleInput, d))

        pagos = [_build(UpsertFacturaPagoInput, p) for p in campos.pop("pagos", None) or []]
        retenciones = [_build(UpsertFacturaRetencionInput, r) for r in campos.pop("retenciones", None) or []]
        info_adicional = [_build(UpsertFacturaInfoAdicionalInput, i) for i in campos.pop("info_adicional", None) or []]
        return _build(
            cls,
            {**campos, "detalles": detalles, "pagos": pagos, "retenciones": retenciones, "info_adicional": info_adicional},
        )

    def to_domain(self, clave_acceso: str) -> Factura:
        return Factura(
            id=self.id,
            ambiente=Ambiente(_coerce_int(self.ambiente, "ambiente")),
            tipo_emision=TipoEmision(_coerce_int(self.tipo_emision, "tipo_emision")),
            empresa=_coerce_int(self.empresa, "empresa"),
            cod_doc=CodigoDocumento(self.cod_doc.strip()),
            estab=Establecimiento(self.estab.strip()),
            pto_emi=PuntoEmision(self.pto_emi.strip()),
            secuencial=Secuencial(self.secuencial.strip()),
            clave_acceso=ClaveAcceso(clave_acceso),
            fecha_emision=_parse_date(self.fecha_emision, "fecha_emision"),
            tipo_id_comprador=TipoIdentificacion(self.tipo_id_comprador.strip()),
            razon_social_comprador=self.razon_social_comprador.strip(),
            id_comprador=IdentificacionTributaria(self.id_comprador.strip()),
            direccion_comprador=_strip_or_none(self.direccion_comprador),
            telefono_comprador=_strip_or_none(self.telefono_comprador),
            correo_comprador=(
                CorreoElectronico(correo) if (correo := _strip_or_none(self.correo_comprador)) else None
            ),
            pk_cliente=_strip_or_none(self.pk_cliente),
            propina=MontoNoNegativo(_coerce_float(self.propina, "propina")),
            moneda=_strip_or_none(self.moneda),
            estado_sri=EstadoSri(self.estado_sri.strip()),
            mensaje_sri=_strip_or_none(self.mensaje_sri),
            fecha_autorizacion=_parse_optional_datetime(self.fecha_autorizacion, "fecha_autorizacion"),
            estado_consolidacion=_strip_or_none(self.estado_consolidacion),
            xml_enviado=_strip_or_none(self.xml_enviado),
            xml_autorizado=_strip_or_none(self.xml_autorizado),
            guia_remision=_strip_or_none(self.guia_remision),
            detalles=[detalle.to_domain() for detalle in self.detalles],
            pagos=[pago.to_domain() for pago in self.pagos],
            retenciones=[retencion.to_domain() for retencion in self.retenciones],
            info_adicional=[campo.to_domain() for campo in self.info_adicional],
        )

    def to_payload(self) -> dict[str, Any]:
        return {
            "cabecera": {
                "id": self.id,
                "ambiente": _coerce_int(self.ambiente, "ambiente"),
                "tipo_emision": _coerce_int(self.tipo_emision, "tipo_emision"),
                "empresa": _coerce_int(self.empresa, "empresa"),
                "cod_doc": self.cod_doc.strip(),
                "estab": self.estab.strip(),
                "pto_emi": self.pto_emi.strip(),
                "secuencial": self.secuencial.strip(),
                "fecha_emision": _parse_date(self.fecha_emision, "fecha_emision").isoformat(),
                "tipo_id_comprador": self.tipo_id_comprador.strip(),
                "razon_social_comprador": self.razon_social_comprador.strip(),
                "id_comprador": self.id_comprador.strip(),
                "direccion_comprador": _strip_or_none(self.direccion_comprador),
                "telefono_comprador": _strip_or_none(self.telefono_comprador),
                "correo_comprador": _strip_or_none(self.correo_comprador),
                "pk_cliente": _strip_or_none(self.pk_cliente),
                "propina": _coerce_float(self.propina, "propina"),
                "moneda": _strip_or_none(self.moneda),
                "estado_sri": self.estado_sri.strip(),
                "mensaje_sri": _strip_or_none(self.mensaje_sri),
                "fecha_autorizacion": _isoformat_or_none(
                    _parse_optional_datetime(self.fecha_autorizacion, "fecha_autorizacion")
                ),
                "estado_consolidacion": _strip_or_none(self.estado_consolidacion),
                "xml_enviado": _strip_or_none(self.xml_enviado),
                "xml_autorizado": _strip_or_none(self.xml_autorizado),
                "guia_remision": _strip_or_none(self.guia_remision),
            },
            "detalles": [detalle.to_payload() for detalle in self.detalles],
            "pagos": [pago.to_payload() for pago in self.pagos],
            "retenciones": [retencion.to_payload() for retencion in self.retenciones],
            "info_adicional": [campo.to_payload() for campo in self.info_adicional],
        }


@dataclass(frozen=True)
class UpsertFacturaOutput:
    action: str
    id: int
    clave_acceso: str
    numero_comprobante: str

    @classmethod
    def from_domain(cls, factura: Factura, action: str) -> "UpsertFacturaOutput":
        return cls(
            action=action,
            id=factura.id,
            clave_acceso=factura.clave_acceso.valor,
            numero_comprobante=(
                f"{factura.cod_doc.valor}-"
                f"{factura.estab.valor}-"
                f"{factura.pto_emi.valor}-"
                f"{factura.secuencial.valor}"
            ),
        )
