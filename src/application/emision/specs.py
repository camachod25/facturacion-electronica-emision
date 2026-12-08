"""Especificacion de cada tipo de comprobante: lo unico que cambia en el flujo comun de emision."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from src.application.emision.ports.xml_generator import XMLGenerator


@dataclass(frozen=True)
class DocumentoSpec:
    codigo: str            # prefijo de eventos de log y modulo: 'factura' -> 'factura.xml.generado'
    singular: str          # para mensajes: 'nota de credito'
    plural: str            # para mensajes: 'notas de credito'
    etiqueta: str          # asunto del correo: 'NOTA DE CREDITO'
    carpeta: str           # carpeta en el storage: /emitidos/<ruc>/<carpeta>/enviadas/<clave>.xml
    cod_doc: str           # '01', '04', ...
    generar_xml: Callable[[XMLGenerator, Any, Any, str | None], str]
    receptor_nombre: Callable[[Any], str]
    receptor_correo: Callable[[Any], str | None]
    clave_payload: str     # clave del JSON de /recibir con la lista: 'notas_credito'
    ruta_url: str          # segmento de URL: 'notas-credito'
    punto_contador: str    # columna de puntos_emision con el ultimo secuencial: 'nota_cred'
    num_key: str           # nombre del numero en el reporte: 'num_nota_credito'
    reporte_archivo: str   # 'Reporte_Notas_Credito.xlsx'
    reporte_hoja: str      # 'NotasCredito'
    reporte_columnas: tuple[str, ...]  # columnas del reporte/Excel, en orden ('numero' -> num_key en la API)
    totales_key: str       # clave de los totales en la API: 'totales_facturas'
    input_cls: Any         # DTO de recepcion: input_cls.from_payload(dict, empresa=id).to_domain(clave)

    @property
    def ruta_enviadas(self) -> str:
        return "/emitidos/{ruc}/" + self.carpeta + "/enviadas/{clave}.xml"

    @property
    def ruta_autorizadas(self) -> str:
        return "/emitidos/{ruc}/" + self.carpeta + "/autorizadas/{clave}_aut.xml"


from src.application.emision.dtos.factura.upsert_factura_dto import UpsertFacturaInput
from src.application.emision.dtos.guia_remision.upsert_guia_remision_dto import UpsertGuiaRemisionInput
from src.application.emision.dtos.liquidacion.upsert_liquidacion_dto import UpsertLiquidacionInput
from src.application.emision.dtos.nota_credito.upsert_nota_credito_dto import UpsertNotaCreditoInput
from src.application.emision.dtos.nota_debito.upsert_nota_debito_dto import UpsertNotaDebitoInput
from src.application.emision.dtos.retencion.upsert_retencion_dto import UpsertRetencionInput

_COLUMNAS_CON_DETALLE = (
    "ambiente", "ruc", "razon_social", "fecha_emision", "clave_acceso", "estado_sri", "numero", "emitido_a",
    "id_comprador", "mensaje_sri", "sub_0", "sub_15", "descuento", "iva", "total",
)

FACTURA = DocumentoSpec(
    codigo="factura",
    singular="factura",
    plural="facturas",
    etiqueta="FACTURA",
    carpeta="facturas",
    cod_doc="01",
    generar_xml=lambda gen, doc, empresa, dir_estab: gen.generate_factura(doc, empresa, dir_estab),
    receptor_nombre=lambda d: d.razon_social_comprador,
    receptor_correo=lambda d: d.correo_comprador.valor if d.correo_comprador else None,
    clave_payload="facturas",
    ruta_url="facturas",
    punto_contador="factura",
    num_key="num_factura",
    reporte_archivo="Reporte_Factura.xlsx",
    reporte_hoja="Facturas",
    reporte_columnas=_COLUMNAS_CON_DETALLE,
    totales_key="totales_facturas",
    input_cls=UpsertFacturaInput,
)

NOTA_CREDITO = DocumentoSpec(
    codigo="nota_credito",
    singular="nota de credito",
    plural="notas de credito",
    etiqueta="NOTA DE CREDITO",
    carpeta="notas_credito",
    cod_doc="04",
    generar_xml=lambda gen, doc, empresa, dir_estab: gen.generate_nota_credito(doc, empresa, dir_estab),
    receptor_nombre=lambda d: d.razon_social_comprador,
    receptor_correo=lambda d: d.correo_comprador.valor if d.correo_comprador else None,
    clave_payload="notas_credito",
    ruta_url="notas-credito",
    punto_contador="nota_cred",
    num_key="num_nota_credito",
    reporte_archivo="Reporte_Notas_Credito.xlsx",
    reporte_hoja="NotasCredito",
    reporte_columnas=_COLUMNAS_CON_DETALLE,
    totales_key="totales_notas_credito",
    input_cls=UpsertNotaCreditoInput,
)

NOTA_DEBITO = DocumentoSpec(
    codigo="nota_debito",
    singular="nota de debito",
    plural="notas de debito",
    etiqueta="NOTA DE DEBITO",
    carpeta="notas_debito",
    cod_doc="05",
    generar_xml=lambda gen, doc, empresa, dir_estab: gen.generate_nota_debito(doc, empresa, dir_estab),
    receptor_nombre=lambda d: d.razon_social_comprador,
    receptor_correo=lambda d: d.correo_comprador.valor if d.correo_comprador else None,
    clave_payload="notas_debito",
    ruta_url="notas-debito",
    punto_contador="nota_deb",
    num_key="num_nota_debito",
    reporte_archivo="Reporte_Notas_Debito.xlsx",
    reporte_hoja="NotasDebito",
    reporte_columnas=(
        "ambiente", "ruc", "razon_social", "fecha_emision", "clave_acceso", "estado_sri", "numero", "emitido_a",
        "id_comprador", "mensaje_sri", "total_sin_impuestos", "total_impuestos", "total",
    ),
    totales_key="totales_notas_debito",
    input_cls=UpsertNotaDebitoInput,
)

LIQUIDACION = DocumentoSpec(
    codigo="liquidacion",
    singular="liquidacion",
    plural="liquidaciones",
    etiqueta="LIQUIDACION DE COMPRA",
    carpeta="liquidaciones",
    cod_doc="03",
    generar_xml=lambda gen, doc, empresa, dir_estab: gen.generate_liquidacion(doc, empresa, dir_estab),
    receptor_nombre=lambda d: d.razon_social_proveedor,
    receptor_correo=lambda d: d.correo_proveedor.valor if d.correo_proveedor else None,
    clave_payload="liquidaciones",
    ruta_url="liquidaciones",
    punto_contador="liq_com",
    num_key="num_liquidacion",
    reporte_archivo="Reporte_Liquidaciones.xlsx",
    reporte_hoja="Liquidaciones",
    reporte_columnas=tuple("id_proveedor" if c == "id_comprador" else c for c in _COLUMNAS_CON_DETALLE),
    totales_key="totales_liquidaciones",
    input_cls=UpsertLiquidacionInput,
)

RETENCION = DocumentoSpec(
    codigo="retencion",
    singular="retencion",
    plural="retenciones",
    etiqueta="COMPROBANTE DE RETENCION",
    carpeta="retenciones",
    cod_doc="07",
    generar_xml=lambda gen, doc, empresa, dir_estab: gen.generate_retencion(doc, empresa, dir_estab),
    receptor_nombre=lambda d: d.razon_social_sujeto_retenido,
    receptor_correo=lambda d: d.correo_sujeto_retenido.valor if d.correo_sujeto_retenido else None,
    clave_payload="retenciones",
    ruta_url="retenciones",
    punto_contador="comp_ret",
    num_key="num_retencion",
    reporte_archivo="Reporte_Retenciones.xlsx",
    reporte_hoja="Retenciones",
    reporte_columnas=(
        "ambiente", "ruc", "razon_social", "fecha_emision", "clave_acceso", "estado_sri", "numero", "emitido_a",
        "id_sujeto_retenido", "mensaje_sri", "total_retenido",
    ),
    totales_key="totales_retenciones",
    input_cls=UpsertRetencionInput,
)

GUIA_REMISION = DocumentoSpec(
    codigo="guia_remision",
    singular="guia de remision",
    plural="guias de remision",
    etiqueta="GUIA DE REMISION",
    carpeta="guias_remision",
    cod_doc="06",
    generar_xml=lambda gen, doc, empresa, dir_estab: gen.generate_guia_remision(doc, empresa, dir_estab),
    receptor_nombre=lambda d: d.razon_social_transportista,
    receptor_correo=lambda d: d.correo_transportista.valor if d.correo_transportista else None,
    clave_payload="guias_remision",
    ruta_url="guias-remision",
    punto_contador="guia_rem",
    num_key="num_guia",
    reporte_archivo="Reporte_Guias_Remision.xlsx",
    reporte_hoja="GuiasRemision",
    reporte_columnas=(
        "ambiente", "ruc", "razon_social", "clave_acceso", "estado_sri", "numero", "destinatario",
        "ruc_transportista", "mensaje_sri", "fecha_ini_transporte", "fecha_fin_transporte",
    ),
    totales_key="totales_guias_remision",
    input_cls=UpsertGuiaRemisionInput,
)

ESPECIFICACIONES: dict[str, DocumentoSpec] = {
    "facturas": FACTURA,
    "notas_credito": NOTA_CREDITO,
    "notas_debito": NOTA_DEBITO,
    "liquidaciones": LIQUIDACION,
    "retenciones": RETENCION,
    "guias_remision": GUIA_REMISION,
}
