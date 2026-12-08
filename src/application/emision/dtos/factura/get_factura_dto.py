from __future__ import annotations

from dataclasses import dataclass

from src.domain.emision.entities.factura import Factura
from src.domain.emision.value_objects.identificadores import ClaveAcceso


@dataclass(frozen=True)
class GetFacturaInput:
    id: int | None = None
    clave_acceso: str | None = None
    incluir_xml: bool = False
    incluir_ride: bool = False

    def __post_init__(self) -> None:
        if self.id is None and self.clave_acceso is None:
            raise ValueError("Debe enviar 'id' o 'clave_acceso'.")
        if self.id is not None and not isinstance(self.id, int):
            raise ValueError("El id debe ser entero.")
        if self.clave_acceso is not None:
            if not isinstance(self.clave_acceso, str):
                raise ValueError("La clave_acceso debe ser texto.")
            ClaveAcceso(self.clave_acceso.strip())
        if not isinstance(self.incluir_xml, bool):
            raise ValueError("incluir_xml debe ser booleano.")
        if not isinstance(self.incluir_ride, bool):
            raise ValueError("incluir_ride debe ser booleano.")


@dataclass(frozen=True)
class GetFacturaDetalleOutput:
    codigo_principal: str
    codigo_auxiliar: str | None
    descripcion: str
    cantidad: str
    precio_unitario: str
    descuento: str
    precio_total_sin_impuestos: str


@dataclass(frozen=True)
class GetFacturaPagoOutput:
    forma_pago: str
    total: str
    plazo: int | None
    unidad_tiempo: str | None


@dataclass(frozen=True)
class GetFacturaRetencionOutput:
    codigo: int
    codigo_porcentaje: str
    tarifa: str
    valor: str


@dataclass(frozen=True)
class GetFacturaInfoAdicionalOutput:
    nombre: str
    valor: str


@dataclass(frozen=True)
class GetFacturaOutput:
    id: int
    ambiente: int
    tipo_emision: int
    empresa: int
    cod_doc: str
    estab: str
    pto_emi: str
    secuencial: str
    clave_acceso: str
    numero_comprobante: str
    fecha_emision: str
    tipo_id_comprador: str
    razon_social_comprador: str
    id_comprador: str
    correo_comprador: str | None
    estado_sri: str
    propina: str
    direccion_comprador: str | None = None
    telefono_comprador: str | None = None
    pk_cliente: str | None = None
    moneda: str | None = None
    mensaje_sri: str | None = None
    fecha_autorizacion: str | None = None
    estado_consolidacion: str | None = None
    guia_remision: str | None = None
    detalles: list[GetFacturaDetalleOutput] | None = None
    pagos: list[GetFacturaPagoOutput] | None = None
    retenciones: list[GetFacturaRetencionOutput] | None = None
    info_adicional: list[GetFacturaInfoAdicionalOutput] | None = None
    xml: str | None = None
    ride: str | None = None
    mime_type: str | None = None

    @classmethod
    def from_domain(
        cls,
        factura: Factura,
        xml: str | None = None,
        ride: str | None = None,
        mime_type: str | None = None,
    ) -> "GetFacturaOutput":
        return cls(
            id=factura.id,
            ambiente=factura.ambiente.valor,
            tipo_emision=factura.tipo_emision.valor,
            empresa=factura.empresa,
            cod_doc=factura.cod_doc.valor,
            estab=factura.estab.valor,
            pto_emi=factura.pto_emi.valor,
            secuencial=factura.secuencial.valor,
            clave_acceso=factura.clave_acceso.valor,
            numero_comprobante=(
                f"{factura.cod_doc.valor}-"
                f"{factura.estab.valor}-"
                f"{factura.pto_emi.valor}-"
                f"{factura.secuencial.valor}"
            ),
            fecha_emision=factura.fecha_emision.isoformat(),
            tipo_id_comprador=factura.tipo_id_comprador.valor,
            razon_social_comprador=factura.razon_social_comprador,
            id_comprador=factura.id_comprador.valor,
            correo_comprador=factura.correo_comprador.valor if factura.correo_comprador else None,
            estado_sri=factura.estado_sri.valor,
            propina=str(factura.propina.valor),
            direccion_comprador=factura.direccion_comprador,
            telefono_comprador=factura.telefono_comprador,
            pk_cliente=factura.pk_cliente,
            moneda=factura.moneda,
            mensaje_sri=factura.mensaje_sri,
            fecha_autorizacion=(
                factura.fecha_autorizacion.isoformat() if factura.fecha_autorizacion is not None else None
            ),
            estado_consolidacion=factura.estado_consolidacion,
            guia_remision=factura.guia_remision,
            detalles=[
                GetFacturaDetalleOutput(
                    codigo_principal=detalle.codigo_principal,
                    codigo_auxiliar=detalle.codigo_auxiliar,
                    descripcion=detalle.descripcion,
                    cantidad=str(detalle.cantidad.valor),
                    precio_unitario=str(detalle.precio_unitario.valor),
                    descuento=str(detalle.descuento.valor),
                    precio_total_sin_impuestos=str(detalle.precio_total_sin_impuestos.valor),
                )
                for detalle in factura.detalles
            ],
            pagos=[
                GetFacturaPagoOutput(
                    forma_pago=pago.forma_pago.valor,
                    total=str(pago.total.valor),
                    plazo=pago.plazo,
                    unidad_tiempo=pago.unidad_tiempo,
                )
                for pago in factura.pagos
            ],
            retenciones=[
                GetFacturaRetencionOutput(
                    codigo=retencion.codigo,
                    codigo_porcentaje=retencion.codigo_porcentaje,
                    tarifa=str(retencion.tarifa.valor),
                    valor=str(retencion.valor.valor),
                )
                for retencion in factura.retenciones
            ],
            info_adicional=[
                GetFacturaInfoAdicionalOutput(
                    nombre=campo.nombre,
                    valor=campo.valor,
                )
                for campo in factura.info_adicional
            ],
            xml=xml,
            ride=ride,
            mime_type=mime_type,
        )
