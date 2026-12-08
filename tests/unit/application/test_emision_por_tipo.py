"""Pruebas del flujo de emision que se ejecutan para CADA tipo de comprobante registrado."""
from __future__ import annotations

import base64
from dataclasses import replace
from pathlib import Path

import pytest
from lxml import etree

from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveDocumentosInput
from src.application.emision.dtos.factura.report_dto import DocumentoReporteFiltrosInput
from src.application.emision.services.ride_builder import RideBuilder
from src.application.logs.ports.logs_repository import LogFiltros
from src.domain.empresas.value_objects.regimen_texto import RegimenEmpresa
from src.infrastructure.adapters.generators.etree_xml import EtreeXMLGenerator
from src.infrastructure.adapters.logging.db_activity_logger import DbActivityLogger
from src.infrastructure.adapters.pdf.jinja_renderer import JinjaPDFRenderer
from src.infrastructure.adapters.pdf.python_barcode_creator import PythonBarcodeCreator
from src.infrastructure.adapters.pdf.xml_to_context_mapper import XMLToContextMapper
from src.infrastructure.adapters.reports.openpyxl_exporter import OpenpyxlReportExporter
from src.infrastructure.persistence.in_memory.in_memory_logs_repository import InMemoryLogsRepository
from tests.helpers.emision_fixtures import Emision, FakeFileStorage
from tests.helpers.emision_tipos import ROOT, TIPOS, TipoCaso, autorizar_con_xml_real, scope_de, validar_xsd
from tests.unit.application.test_emision_flujo_completo import FakeMail

tipos = pytest.mark.parametrize("caso", TIPOS, ids=[t.nombre for t in TIPOS])


def _em(caso: TipoCaso, **kw) -> Emision:
    return Emision(spec=caso.spec, repo_cls=caso.repo, **kw)


def _recibir(em: Emision, caso: TipoCaso, **overrides):
    return em.receive.execute(ReceiveDocumentosInput(scope_de(em), [caso.payload(**overrides)]))


@tipos
@pytest.mark.unit
def test_recibir_deja_el_documento_pendiente_con_clave_de_49_digitos(caso: TipoCaso) -> None:
    em = _em(caso)
    result = _recibir(em, caso)
    assert result.is_success is True and result.value.processed == 1 and result.value.errors == []
    assert result.value.message == f"{caso.spec.plural} recibidas"

    [doc] = em.repo.listar_por_estado(em.id_empresa)
    assert doc.estado_sri.valor == "PENDIENTE" and len(doc.clave_acceso.valor) == 49
    assert doc.cod_doc.valor == caso.spec.cod_doc
    caso.hijos_ok(doc)


@tipos
@pytest.mark.unit
def test_recibir_actualiza_el_contador_del_punto_de_emision_correcto(caso: TipoCaso) -> None:
    em = _em(caso)
    _recibir(em, caso)
    estab = em.estabs.obtener(id_empresa=em.id_empresa, establecimiento="001")
    [pto] = em.ptos.listar(id_establecimiento=estab.id, punto_emision="002")
    contador = caso.spec.punto_contador
    assert getattr(pto, contador).valor == int(caso.payload()["secuencial"])
    otros = [c for c in ("factura", "nota_deb", "nota_cred", "comp_ret", "liq_com", "guia_rem") if c != contador]
    assert all(getattr(pto, c).valor == 0 for c in otros)


@tipos
@pytest.mark.unit
def test_recibir_el_mismo_documento_dos_veces_no_lo_duplica(caso: TipoCaso) -> None:
    em = _em(caso)
    _recibir(em, caso)
    _recibir(em, caso, motivo="otro motivo") if "motivo" in caso.payload() else _recibir(em, caso)
    assert len(em.repo.listar_por_estado(em.id_empresa)) == 1


@tipos
@pytest.mark.unit
def test_recibir_reporta_el_error_por_documento_sin_frenar_el_lote(caso: TipoCaso) -> None:
    em = _em(caso)
    base = caso.payload()
    malo = caso.payload(secuencial="000000099", pk_cliente="PK-MALO", **{caso.campo_correo: "no-es-correo"})
    result = em.receive.execute(ReceiveDocumentosInput(scope_de(em), [malo, base]))
    assert result.value.processed == 1
    assert result.value.errors[0]["documento"] == "PK-MALO" and "000000099" in result.value.errors[0]["error"]


@tipos
@pytest.mark.unit
def test_el_xml_generado_es_valido_contra_el_xsd_del_sri(caso: TipoCaso) -> None:
    em = _em(caso)
    _recibir(em, caso)
    em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), clave_firma="x"))
    [doc] = em.repo.listar_por_estado(em.id_empresa)
    assert doc.estado_sri.valor == "XML_GENERADO"
    assert doc.xml_enviado == f"/emitidos/{em.empresas.obtener(id=em.id_empresa).ruc}/{caso.spec.carpeta}/enviadas/{doc.clave_acceso.valor}.xml"

    xml = base64.b64decode(em.storage.files[doc.xml_enviado][0]).decode()
    assert etree.fromstring(xml.encode()).tag == caso.raiz_xml
    validar_xsd(xml, caso.xsd)


@tipos
@pytest.mark.unit
def test_flujo_completo_hasta_autorizado_y_ride_real(caso: TipoCaso) -> None:
    mail = FakeMail()
    storage = FakeFileStorage()
    ride = RideBuilder(
        file_storage=storage,
        pdf_renderer=JinjaPDFRenderer(templates_dir=ROOT / "templates"),
        xml_mapper=XMLToContextMapper(),
        barcode_creator=PythonBarcodeCreator(),
    )
    em = _em(caso, ride_builder=ride, mail_sender=mail, exporter=OpenpyxlReportExporter())
    ride.file_storage = em.storage
    autorizar_con_xml_real(em)

    payload = caso.payload(estado_consolidacion="P")
    result = em.services.emitir.execute(scope_de(em), "clave", [payload])
    assert result.is_success is True, result.error
    [item] = result.value.facturas
    assert item.estado_sri == "AUTORIZADO"

    [(correo, _, _, contexto)] = mail.enviados
    assert contexto["doc"] == caso.spec.etiqueta and correo.asunto.valor == f"{caso.spec.etiqueta} - {item.clave_acceso}"
    pdf = next(a for a in correo.adjuntos if a.nombre.endswith(".pdf"))
    assert base64.b64decode(pdf.b64)[:4] == b"%PDF"

    # xml / ride por el caso de uso generico
    xml = em.services.archivo.execute(item.clave_acceso, "xml").unwrap()
    assert b"<autorizaciones>" in base64.b64decode(xml.contenido)
    inexistente = em.services.archivo.execute("9" * 49, "ride")
    assert inexistente.error.code == "ENTITY_NOT_FOUND"


@tipos
@pytest.mark.unit
def test_consolidar_y_anular_usan_el_nombre_del_tipo(caso: TipoCaso) -> None:
    em = _em(caso)
    _recibir(em, caso, estado_consolidacion="P")
    [doc] = em.repo.listar_por_estado(em.id_empresa)
    clave = doc.clave_acceso.valor
    assert em.services.consultar.execute(scope_de(em)).value.facturas[0].clave_acceso == clave

    res = em.services.consolidar.execute(scope_de(em), clave)
    assert res.value.message == f"{caso.spec.singular} {clave} consolidada con éxito"
    assert em.services.consultar.execute(scope_de(em)).value.message == f"no hay {caso.spec.plural} pendientes de consolidacion"
    assert em.services.anular.execute(scope_de(em), clave).is_success is True
    assert em.repo.obtener(clave_acceso=clave).estado_sri.valor == "ANULADO"
    assert em.services.consolidar.execute(scope_de(em), "9" * 49).error.details["entity"] == caso.spec.singular.capitalize()


@tipos
@pytest.mark.unit
def test_listar_y_exportar(caso: TipoCaso) -> None:
    openpyxl = pytest.importorskip("openpyxl")
    from io import BytesIO

    em = _em(caso, exporter=OpenpyxlReportExporter())
    _recibir(em, caso)
    lista = em.services.listar.execute(DocumentoReporteFiltrosInput()).unwrap()
    [fila] = lista.items
    assert fila["numero"] == caso.numero
    assert {k: fila[k] for k in caso.fila} == caso.fila
    # El portal de Emitidos lee tres montos mas de los que exporta el Excel; el reporte solo se acota a las suyas
    columnas = list(caso.spec.reporte_columnas)
    extras = [k for k in fila.valores if k not in columnas]
    assert [k for k in fila.valores if k in columnas] == columnas
    assert set(extras) <= {"total_sin_impuestos", "total_impuestos", "importe_total"}

    exportado = em.services.exportar.execute(
        DocumentoReporteFiltrosInput(fecha_desde="2025-01-01", fecha_hasta="2025-02-01")
    ).unwrap()
    assert exportado.filename == caso.spec.reporte_archivo
    assert caso.spec.reporte_hoja in openpyxl.load_workbook(BytesIO(base64.b64decode(exportado.content))).sheetnames


@tipos
@pytest.mark.unit
def test_los_logs_usan_el_prefijo_del_tipo_y_siguen_al_documento(caso: TipoCaso) -> None:
    logs = InMemoryLogsRepository()
    em = _em(caso, logger=DbActivityLogger(logs, nivel_minimo="debug"))
    autorizar_con_xml_real(em)
    _recibir(em, caso)
    em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), "x"))
    em.send_sri.execute(scope_de(em))
    em.authorize.execute(scope_de(em))

    clave = em.repo.listar_por_estado(em.id_empresa)[0].clave_acceso.valor
    eventos = [e.evento for e in logs.listar(LogFiltros(clave_acceso=clave), limit=50, ascendente=True)]
    c = caso.spec.codigo
    assert eventos == [f"{c}.recibida", f"{c}.xml.generado", f"{c}.sri.enviada", f"{c}.sri.autorizada"]


RUC_PROVEEDOR = "0999999999001"


@tipos
@pytest.mark.unit
def test_el_xml_lleva_el_ruc_del_proveedor_en_la_info_adicional_y_sigue_valido(caso: TipoCaso) -> None:
    em = _em(caso, xml_generator=EtreeXMLGenerator(ruc_proveedor=RUC_PROVEEDOR))
    _recibir(em, caso)
    em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), clave_firma="x"))
    [doc] = em.repo.listar_por_estado(em.id_empresa)

    xml = base64.b64decode(em.storage.files[doc.xml_enviado][0]).decode()
    campos = etree.fromstring(xml.encode()).findall("infoAdicional/campoAdicional")
    assert [c.text for c in campos if c.get("nombre") == "RUC Proveedor"] == [RUC_PROVEEDOR]
    validar_xsd(xml, caso.xsd)


@tipos
@pytest.mark.unit
def test_el_xml_lleva_el_regimen_de_la_empresa_y_sigue_valido(caso: TipoCaso) -> None:
    em = _em(caso, xml_generator=EtreeXMLGenerator(ruc_proveedor=RUC_PROVEEDOR))
    empresa = em.empresas.obtener(id=em.id_empresa)
    em.empresas.upsert(replace(empresa, regimen=RegimenEmpresa("Negocio Popular")))
    _recibir(em, caso)
    em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), clave_firma="x"))
    [doc] = em.repo.listar_por_estado(em.id_empresa)

    xml = base64.b64decode(em.storage.files[doc.xml_enviado][0]).decode()
    campos = [c.get("nombre") for c in etree.fromstring(xml.encode()).findall("infoAdicional/campoAdicional")]
    assert campos[-2:] == ["Régimen", "RUC Proveedor"]
    validar_xsd(xml, caso.xsd)


@tipos
@pytest.mark.unit
def test_sin_ruc_de_proveedor_configurado_el_xml_no_lo_lleva(caso: TipoCaso) -> None:
    em = _em(caso)
    _recibir(em, caso)
    em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), clave_firma="x"))
    [doc] = em.repo.listar_por_estado(em.id_empresa)

    xml = base64.b64decode(em.storage.files[doc.xml_enviado][0]).decode()
    assert "RUC Proveedor" not in xml


class _RendererQueDevuelveHtml(JinjaPDFRenderer):
    """Misma plantilla del RIDE, pero devuelve el HTML (en base64) para poder leer lo que se imprime."""

    def render_pdf(self, template: str, context: dict) -> str:
        return base64.b64encode(self.render_html(template, context).encode()).decode()


@tipos
@pytest.mark.unit
def test_el_ride_muestra_el_ruc_del_proveedor_en_la_info_adicional(caso: TipoCaso) -> None:
    mail = FakeMail()
    ride = RideBuilder(
        file_storage=FakeFileStorage(),
        pdf_renderer=_RendererQueDevuelveHtml(templates_dir=ROOT / "templates"),
        xml_mapper=XMLToContextMapper(),
        barcode_creator=PythonBarcodeCreator(),
    )
    em = _em(
        caso, ride_builder=ride, mail_sender=mail, exporter=OpenpyxlReportExporter(),
        xml_generator=EtreeXMLGenerator(ruc_proveedor=RUC_PROVEEDOR),
    )
    ride.file_storage = em.storage
    autorizar_con_xml_real(em)

    result = em.services.emitir.execute(scope_de(em), "clave", [caso.payload(estado_consolidacion="P")])
    assert result.is_success is True, result.error

    [(correo, _, _, _)] = mail.enviados
    html = base64.b64decode(next(a for a in correo.adjuntos if a.nombre.endswith(".pdf")).b64).decode()
    assert "Información Adicional" in html and "RUC Proveedor:" in html and RUC_PROVEEDOR in html
