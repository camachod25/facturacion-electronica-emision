"""Casos por tipo de comprobante para las pruebas parametrizadas de emision."""
from __future__ import annotations

import base64
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from lxml import etree

from src.infrastructure.persistence.in_memory.in_memory_emision_repository import (
    InMemoryDocumentoRepository,
    InMemoryGuiaRemisionRepository,
    InMemoryLiquidacionRepository,
    InMemoryNotaDebitoRepository,
    InMemoryRetencionRepository,
)

from src.application.emision.dtos.factura.batch_dto import EmpresaScope
from src.application.emision.ports.sri_comprobantes_gateway import AutorizacionResult
from src.application.emision.specs import (
    FACTURA,
    GUIA_REMISION,
    LIQUIDACION,
    NOTA_CREDITO,
    NOTA_DEBITO,
    RETENCION,
    DocumentoSpec,
)
from tests.helpers.emision_fixtures import (
    RUC_EMPRESA,
    Emision,
    factura_payload,
    guia_remision_payload,
    nota_credito_payload,
    liquidacion_payload,
    nota_debito_payload,
    retencion_payload,
)

ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = ROOT / "context" / "schemas"

# El XSD del SRI importa xmldsig-core-schema.xsd (no incluido en el repo): se reemplaza por un stub
# que acepta cualquier contenido en ds:Signature. El resto del esquema se valida tal cual.
_XMLDSIG_STUB = b"""<?xml version="1.0"?>
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:ds="http://www.w3.org/2000/09/xmldsig#"
           targetNamespace="http://www.w3.org/2000/09/xmldsig#" elementFormDefault="qualified">
  <xs:element name="Signature">
    <xs:complexType><xs:sequence><xs:any processContents="skip" minOccurs="0" maxOccurs="unbounded"/></xs:sequence>
      <xs:anyAttribute processContents="skip"/></xs:complexType>
  </xs:element>
</xs:schema>"""


def validar_xsd(xml: str, xsd: Path) -> None:
    with tempfile.TemporaryDirectory() as carpeta:
        (Path(carpeta) / "xmldsig-core-schema.xsd").write_bytes(_XMLDSIG_STUB)
        destino = Path(carpeta) / "esquema.xsd"
        destino.write_bytes(xsd.read_bytes())
        schema = etree.XMLSchema(etree.parse(str(destino)))
    schema.assertValid(etree.fromstring(xml.encode("utf-8")))


@dataclass(frozen=True)
class TipoCaso:
    nombre: str
    spec: DocumentoSpec
    payload: Callable[..., dict]
    xsd: Path
    raiz_xml: str
    numero: str          # numero esperado en el reporte
    fila: dict           # columnas esperadas (ademas del numero) en el reporte del documento de ejemplo
    repo: type           # repositorio en memoria del tipo
    hijos_ok: Callable   # verifica los hijos del documento recibido (detalles, impuestos, motivos...)
    campo_correo: str = "correo_comprador"  # campo del correo del receptor en el payload


def _hijos_con_detalle(doc) -> None:
    assert doc.detalles[0].impuestos[0].codigo_porcentaje == 4
    assert doc.detalles[0].detalles_adicionales[0].nombre == "Color"


def _hijos_retencion(doc) -> None:
    d = doc.docs_sustento[0]
    assert d.impuestos[0].base_imponible.valor == 100 and len(d.retenciones) == 2 and d.pagos[0].total.valor == 115


def _hijos_guia(doc) -> None:
    d = doc.destinatarios[0]
    assert d.id_destinatario.valor == "0999999999" and d.detalles[0].cantidad.valor == 3
    assert d.detalles[0].detalles_adicionales[0].nombre == "Lote"


def _hijos_nota_debito(doc) -> None:
    assert doc.impuestos[0].codigo_porcentaje == 4
    assert doc.motivos[0].razon == "Intereses de mora" and doc.pagos[0].total.valor == 11.5


TIPOS: list[TipoCaso] = [
    TipoCaso("factura", FACTURA, factura_payload, SCHEMAS / "factura" / "factura_V1.1.0.xsd", "factura",
             "001-002-000000015", {"emitido_a": "María Pérez", "sub_15": 10.0, "iva": 1.5, "total": 11.5},
             InMemoryDocumentoRepository, lambda d: _hijos_con_detalle(d)),
    TipoCaso("nota_credito", NOTA_CREDITO, nota_credito_payload, SCHEMAS / "nota_credito" / "NotaCredito_V1.1.0.xsd",
             "notaCredito", "001-002-000000007", {"emitido_a": "María Pérez", "sub_15": 10.0, "iva": 1.5, "total": 11.5},
             InMemoryDocumentoRepository, lambda d: _hijos_con_detalle(d)),
    TipoCaso("nota_debito", NOTA_DEBITO, nota_debito_payload, SCHEMAS / "nota_debito" / "NotaDebito_V1.0.0.xsd",
             "notaDebito", "001-002-000000003",
             {"emitido_a": "María Pérez", "total_sin_impuestos": 10.0, "total_impuestos": 1.5, "total": 11.5},
             InMemoryNotaDebitoRepository, lambda d: _hijos_nota_debito(d)),
    TipoCaso("liquidacion", LIQUIDACION, liquidacion_payload,
             SCHEMAS / "liquidacion_compra" / "LiquidacionCompra_V1.1.0.xsd", "liquidacionCompra",
             "001-002-000000004",
             {"emitido_a": "Proveedor Pérez", "id_proveedor": "0102030405", "sub_15": 10.0, "iva": 1.5, "total": 11.5},
             InMemoryLiquidacionRepository, lambda d: _hijos_con_detalle(d), "correo_proveedor"),
    TipoCaso("retencion", RETENCION, retencion_payload,
             SCHEMAS / "retencion" / "ComprobanteRetencion_V2.0.0.xsd", "comprobanteRetencion",
             "001-002-000000005",
             {"emitido_a": "Proveedor Pérez", "id_sujeto_retenido": "0102030405", "total_retenido": 6.25},
             InMemoryRetencionRepository, lambda d: _hijos_retencion(d), "correo_sujeto_retenido"),
    TipoCaso("guia_remision", GUIA_REMISION, guia_remision_payload,
             SCHEMAS / "guia_remision" / "GuiaRemision_V1.1.0.xsd", "guiaRemision", "001-002-000000006",
             {"destinatario": "Cliente Final", "ruc_transportista": "0102030405", "fecha_ini_transporte": "12-01-2025"},
             InMemoryGuiaRemisionRepository, lambda d: _hijos_guia(d), "correo_transportista"),
]


def autorizar_con_xml_real(em: Emision) -> None:
    """El 'SRI' falso autoriza devolviendo el comprobante firmado dentro de <autorizaciones>."""

    def autorizar(clave_acceso: str, ambiente: int) -> AutorizacionResult:
        doc = em.repo.obtener(clave_acceso=clave_acceso)
        xml = base64.b64decode(em.storage.files[doc.xml_enviado][0]).decode()
        comprobante = etree.tostring(etree.fromstring(xml.encode()).getroottree(), encoding="unicode")
        autorizaciones = (
            "<autorizaciones><autorizacion><estado>AUTORIZADO</estado>"
            f"<numeroAutorizacion>{clave_acceso}</numeroAutorizacion>"
            "<fechaAutorizacion>2025-01-12T10:00:00-05:00</fechaAutorizacion><ambiente>PRUEBAS</ambiente>"
            f"<comprobante><![CDATA[{comprobante}]]></comprobante></autorizacion></autorizaciones>"
        )
        return AutorizacionResult("AUTORIZADO", "2025-01-12T10:00:00-05:00", autorizaciones, "OK")

    em.sri.autorizar = autorizar


def scope_de(em: Emision) -> EmpresaScope:
    return EmpresaScope(ruc=RUC_EMPRESA)
