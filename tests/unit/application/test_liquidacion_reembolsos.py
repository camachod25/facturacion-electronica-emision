from __future__ import annotations

import base64

import pytest
from lxml import etree

from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveDocumentosInput
from src.application.emision.specs import LIQUIDACION
from tests.helpers.emision_fixtures import Emision, liquidacion_payload
from tests.helpers.emision_tipos import SCHEMAS, scope_de, validar_xsd
from src.infrastructure.persistence.in_memory.in_memory_emision_repository import InMemoryLiquidacionRepository

XSD = SCHEMAS / "liquidacion_compra" / "LiquidacionCompra_V1.1.0.xsd"


def con_reembolsos(**kw) -> dict:
    return liquidacion_payload(
        cod_doc_reembolso=41,
        reembolsos=[
            {
                "tipo_id_proveedor": "05", "id_proveedor": "0102030405", "cod_pais_pago_proveedor": "593",
                "tipo_proveedor": "01", "cod_doc_reembolso": "01", "estab_doc_reembolso": "001",
                "pto_emi_reembolso": "001", "secuencial_reembolso": "000000123",
                "fecha_emision_reembolso": "2025-01-05", "num_autorizacion_reembolso": "1" * 37,
                "impuestos": [
                    {"codigo": 2, "codigo_porcentaje": 4, "tarifa": 15, "base_imponible": 20, "impuesto": 3}
                ],
            }
        ],
        **kw,
    )


@pytest.fixture
def em() -> Emision:
    return Emision(spec=LIQUIDACION, repo_cls=InMemoryLiquidacionRepository)


@pytest.mark.unit
def test_liquidacion_con_reembolsos_genera_xml_valido(em: Emision) -> None:
    assert em.receive.execute(ReceiveDocumentosInput(scope_de(em), [con_reembolsos()])).value.processed == 1
    em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), "x"))
    [liq] = em.repo.listar_por_estado(em.id_empresa)
    assert liq.estado_sri.valor == "XML_GENERADO"
    xml = base64.b64decode(em.storage.files[liq.xml_enviado][0]).decode()
    validar_xsd(xml, XSD)

    doc = etree.fromstring(xml.encode())
    assert doc.findtext("infoLiquidacionCompra/codDocReembolso") == "41"
    assert doc.findtext("infoLiquidacionCompra/totalBaseImponibleReembolso") == "20.00"
    assert doc.findtext("infoLiquidacionCompra/totalImpuestoReembolso") == "3.00"
    assert doc.findtext("infoLiquidacionCompra/totalComprobantesReembolso") == "23.00"
    detalle = doc.find("reembolsos/reembolsoDetalle")
    assert detalle.findtext("secuencialDocReembolso") == "000000123"
    assert detalle.findtext("detalleImpuestos/detalleImpuesto/impuestoReembolso") == "3.00"


@pytest.mark.unit
def test_liquidacion_con_codigo_41_sin_reembolsos_se_rechaza(em: Emision) -> None:
    result = em.receive.execute(
        ReceiveDocumentosInput(scope_de(em), [liquidacion_payload(cod_doc_reembolso=41, pk_cliente="SIN-REEMB")])
    )
    assert result.value.processed == 0
    assert result.value.errors[0]["documento"] == "SIN-REEMB"
    assert "reembolsos es obligatorio" in result.value.errors[0]["error"]


@pytest.mark.unit
def test_liquidacion_con_maquina_fiscal_la_incluye_en_el_xml(em: Emision) -> None:
    payload = liquidacion_payload(maquina_fiscal_marca="HKA", maquina_fiscal_modelo="X1", maquina_fiscal_serie="S99")
    em.receive.execute(ReceiveDocumentosInput(scope_de(em), [payload]))
    em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), "x"))
    [liq] = em.repo.listar_por_estado(em.id_empresa)
    xml = base64.b64decode(em.storage.files[liq.xml_enviado][0]).decode()
    validar_xsd(xml, XSD)
    assert etree.fromstring(xml.encode()).findtext("maquinaFiscal/serie") == "S99"
