from __future__ import annotations

import base64
import copy

import pytest
from lxml import etree

from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveDocumentosInput
from src.application.emision.specs import RETENCION
from src.infrastructure.persistence.in_memory.in_memory_emision_repository import InMemoryRetencionRepository
from tests.helpers.emision_fixtures import Emision, retencion_payload
from tests.helpers.emision_tipos import SCHEMAS, scope_de, validar_xsd

XSD = SCHEMAS / "retencion" / "ComprobanteRetencion_V2.0.0.xsd"


@pytest.fixture
def em() -> Emision:
    return Emision(spec=RETENCION, repo_cls=InMemoryRetencionRepository)


def _xml(em: Emision, payload: dict) -> etree._Element:
    result = em.receive.execute(ReceiveDocumentosInput(scope_de(em), [payload]))
    assert result.value.errors == [], result.value.errors
    em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), "x"))
    [ret] = em.repo.listar_por_estado(em.id_empresa)
    xml = base64.b64decode(em.storage.files[ret.xml_enviado][0]).decode()
    validar_xsd(xml, XSD)
    return etree.fromstring(xml.encode())


@pytest.mark.unit
def test_numero_del_documento_sustento_va_sin_guiones_y_los_totales_salen_de_los_impuestos(em: Emision) -> None:
    doc = _xml(em, retencion_payload()).find("docsSustento/docSustento")
    assert doc.findtext("numDocSustento") == "001001000000123"
    assert doc.findtext("totalSinImpuestos") == "100.00" and doc.findtext("importeTotal") == "115.00"
    assert [r.findtext("valorRetenido") for r in doc.findall("retenciones/retencion")] == ["1.75", "4.50"]
    assert doc.find("retenciones/retencion/dividendos") is None


@pytest.mark.unit
def test_acepta_el_numero_de_documento_en_15_digitos(em: Emision) -> None:
    payload = retencion_payload()
    payload["docs_sustento"][0]["num_doc_sustento"] = "001001000000123"
    assert _xml(em, payload).findtext("docsSustento/docSustento/numDocSustento") == "001001000000123"


@pytest.mark.unit
def test_retencion_de_dividendos_y_banano(em: Emision) -> None:
    payload = retencion_payload()
    retenciones = payload["docs_sustento"][0]["retenciones"]
    retenciones[0].update(fecha_pago_div="2025-01-10", im_renta_soc=12.5, ejer_fis_ut_div=2024)
    retenciones[1].update(codigo_retencion="341", num_caj_ban=10, prec_caj_ban=2.5)
    raiz = _xml(em, payload)
    div = raiz.find("docsSustento/docSustento/retenciones/retencion/dividendos")
    assert (div.findtext("fechaPagoDiv"), div.findtext("imRentaSoc"), div.findtext("ejerFisUtDiv")) == ("10/01/2025", "12.50", "2024")
    banano = raiz.findall("docsSustento/docSustento/retenciones/retencion")[1].find("compraCajBanano")
    assert (banano.findtext("numCajBan"), banano.findtext("precCajBan")) == ("10", "2.50")


@pytest.mark.unit
def test_pago_al_exterior_incluye_el_regimen_fiscal(em: Emision) -> None:
    payload = retencion_payload()
    payload["docs_sustento"][0].update(
        pago_ext_loc="02", tipo_regi="02", pago_efec_pago="593", aplic_conv_dob_trib="NO",
        pag_ext_suj_ret_nor_leg="NO", pago_reg_fis="NO",
    )
    doc = _xml(em, payload).find("docsSustento/docSustento")
    assert [doc.findtext(t) for t in ("tipoRegi", "paisEfecPago", "aplicConvDobTrib", "pagExtSujRetNorLeg", "pagoRegFis")] == [
        "02", "593", "NO", "NO", "NO",
    ]


def _con_reembolso(**kw) -> dict:
    payload = retencion_payload()
    payload["docs_sustento"][0].update(
        cod_doc_sustento="41",
        reembolsos=[
            {
                "tipo_id_proveedor": "05", "id_proveedor": "0102030405", "cod_pais_pago_proveedor": "593",
                "tipo_proveedor": "01", "cod_doc_reembolso": "01", "estab_doc_reembolso": "001",
                "pto_emi_reembolso": "001", "secuencial_reembolso": "000000123",
                "fecha_emision_reembolso": "2025-01-05", "num_autorizacion_reembolso": "1" * 37,
                "impuestos": [{"codigo": 2, "codigo_porcentaje": 4, "tarifa": 15, "base_imponible": 20, "impuesto": 3}],
            }
        ],
        **kw,
    )
    return payload


@pytest.mark.unit
def test_documento_sustento_41_con_reembolsos(em: Emision) -> None:
    doc = _xml(em, _con_reembolso()).find("docsSustento/docSustento")
    assert (doc.findtext("totalComprobantesReembolso"), doc.findtext("totalBaseImponibleReembolso")) == ("23.00", "20.00")
    assert doc.findtext("reembolsos/reembolsoDetalle/numeroAutorizacionDocReemb") == "1" * 37


@pytest.mark.unit
def test_documento_sustento_41_sin_reembolsos_se_rechaza(em: Emision) -> None:
    payload = retencion_payload(pk_cliente="SIN-REEMB")
    payload["docs_sustento"][0]["cod_doc_sustento"] = "41"
    result = em.receive.execute(ReceiveDocumentosInput(scope_de(em), [payload]))
    assert result.value.processed == 0 and "reembolsos es obligatorio" in result.value.errors[0]["error"]


@pytest.mark.unit
def test_retencion_sin_documentos_sustento_se_rechaza(em: Emision) -> None:
    payload = copy.deepcopy(retencion_payload(pk_cliente="SIN-DOCS"))
    payload["docs_sustento"] = []
    result = em.receive.execute(ReceiveDocumentosInput(scope_de(em), [payload]))
    assert result.value.processed == 0 and "docs_sustento es obligatorio" in result.value.errors[0]["error"]
