from __future__ import annotations

import base64
from pathlib import Path

import pytest
from lxml import etree

from src.application.emision.dtos.factura.batch_dto import EmpresaScope
from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.dtos.factura.get_factura_dto import GetFacturaInput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveFacturasInput
from src.application.emision.dtos.factura.report_dto import DocumentoReporteFiltrosInput
from src.application.emision.ports.sri_comprobantes_gateway import AutorizacionResult
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveFacturasInput as _Recv
from src.application.emision.services.documento_archivos import DocumentoArchivos
from src.application.emision.specs import FACTURA
from src.application.emision.use_cases.documento.emitir_documentos import EmitirDocumentosUseCase
from src.application.emision.use_cases.documento.export_documentos import ExportEmitidosUseCase
from src.application.emision.services.ride_builder import RideBuilder
from src.application.emision.use_cases.factura.get_factura import GetFacturaUseCase
from src.application.emision.use_cases.documento.list_documentos import ListEmitidosUseCase
from src.application.emision.use_cases.documento.manage_documentos import ConsultarEmitidasUseCase
from src.application.emision.use_cases.documento.send_email_documentos import SendEmailDocumentosUseCase
from src.application.mail.ports.mail_sender import MailSender
from src.infrastructure.adapters.pdf.jinja_renderer import JinjaPDFRenderer
from src.infrastructure.adapters.reports.openpyxl_exporter import OpenpyxlReportExporter
from src.infrastructure.adapters.pdf.python_barcode_creator import PythonBarcodeCreator
from src.infrastructure.adapters.pdf.xml_to_context_mapper import XMLToContextMapper
from tests.helpers.emision_fixtures import RUC_EMPRESA, Emision, FakeFileStorage, factura_payload

ROOT = Path(__file__).resolve().parents[3]


class FakeMail(MailSender):
    def __init__(self) -> None:
        self.enviados = []

    def send_mail(self, mail, template, logo, context=None):
        self.enviados.append((mail, template, logo, context))


class Pipeline:
    """Emision completa con repositorios en memoria, RIDE real (WeasyPrint) y correo falso."""

    def __init__(self) -> None:
        self.mail = FakeMail()
        storage_placeholder = FakeFileStorage()
        ride = RideBuilder(
            file_storage=storage_placeholder,
            pdf_renderer=JinjaPDFRenderer(templates_dir=ROOT / "templates"),
            xml_mapper=XMLToContextMapper(),
            barcode_creator=PythonBarcodeCreator(),
        )
        self.em = Emision(ride_builder=ride, mail_sender=self.mail, exporter=OpenpyxlReportExporter())
        ride.file_storage = self.em.storage
        self.get_factura = GetFacturaUseCase(
            repository=self.em.facturas, file_storage=self.em.storage, ride_builder=ride,
            empresas_repository=self.em.empresas,
        )
        self.email = self.em.services.send_email
        self.consultar = self.em.services.consultar
        self.emitir = self.em.services.emitir
        self.scope = EmpresaScope(ruc=RUC_EMPRESA)
        self._autorizar_con_el_xml_real()

    def _autorizar_con_el_xml_real(self) -> None:
        """El 'SRI' falso autoriza devolviendo el comprobante firmado dentro de <autorizaciones>."""
        em = self.em

        def autorizar(clave_acceso: str, ambiente: int) -> AutorizacionResult:
            factura = em.facturas.obtener(clave_acceso=clave_acceso)
            xml = base64.b64decode(em.storage.files[factura.xml_enviado][0]).decode()
            cuerpo = etree.fromstring(xml.encode()).getroottree()
            comprobante = etree.tostring(cuerpo, encoding="unicode")
            autorizaciones = (
                "<autorizaciones><autorizacion><estado>AUTORIZADO</estado>"
                f"<numeroAutorizacion>{clave_acceso}</numeroAutorizacion>"
                "<fechaAutorizacion>2025-01-02T10:00:00-05:00</fechaAutorizacion><ambiente>PRUEBAS</ambiente>"
                f"<comprobante><![CDATA[{comprobante}]]></comprobante></autorizacion></autorizaciones>"
            )
            return AutorizacionResult("AUTORIZADO", "2025-01-02T10:00:00-05:00", autorizaciones, "OK")

        em.sri.autorizar = autorizar

    def emitir_una(self, **overrides):
        return self.emitir.execute(self.scope, "clave", [factura_payload(estado_consolidacion="P", **overrides)])


@pytest.fixture
def pipe() -> Pipeline:
    return Pipeline()


@pytest.mark.unit
def test_emitir_recorre_todo_el_flujo_y_envia_el_correo(pipe: Pipeline) -> None:
    result = pipe.emitir_una()
    assert result.is_success is True, result.error

    [item] = result.value.facturas
    assert item.estado_sri == "AUTORIZADO" and item.pk_cliente == "PK-15"

    [(mail, template, logo, contexto)] = pipe.mail.enviados
    assert [d.correo.valor for d in mail.destinatarios] == ["maria@example.com"]
    assert mail.asunto.valor == f"FACTURA - {item.clave_acceso}"
    assert sorted(a.nombre for a in mail.adjuntos) == [f"{item.clave_acceso}.pdf", f"{item.clave_acceso}.xml"]
    assert base64.b64decode(next(a for a in mail.adjuntos if a.nombre.endswith(".pdf")).b64)[:4] == b"%PDF"
    assert contexto["from"] == "EMPRESA DE PRUEBA S.A." and contexto["doc"] == "FACTURA"


@pytest.mark.unit
def test_get_factura_entrega_xml_y_ride_del_xml_autorizado_en_formato_autorizaciones(pipe: Pipeline) -> None:
    clave = pipe.emitir_una().value.facturas[0].clave_acceso

    con_xml = pipe.get_factura.execute(GetFacturaInput(clave_acceso=clave, incluir_xml=True)).unwrap()
    assert b"<autorizaciones>" in base64.b64decode(con_xml.xml)

    con_ride = pipe.get_factura.execute(GetFacturaInput(clave_acceso=clave, incluir_ride=True)).unwrap()
    assert base64.b64decode(con_ride.ride)[:4] == b"%PDF"


@pytest.mark.unit
def test_get_factura_por_clave_de_acceso(pipe: Pipeline) -> None:
    clave = pipe.emitir_una().value.facturas[0].clave_acceso
    inexistente = pipe.get_factura.execute(GetFacturaInput(clave_acceso="9" * 49))
    assert inexistente.is_failure is True and inexistente.error.code == "ENTITY_NOT_FOUND"
    propio = pipe.get_factura.execute(GetFacturaInput(clave_acceso=clave))
    assert propio.is_success is True


@pytest.mark.unit
def test_emitir_no_envia_correo_si_no_hay_autorizadas_y_no_falla(pipe: Pipeline) -> None:
    pipe.em.sri.autorizar = lambda clave, amb: AutorizacionResult("NO AUTORIZADO", None, None, "RECHAZADA")
    result = pipe.emitir_una()
    assert result.is_success is True
    assert result.value.facturas[0].estado_sri == "NO AUTORIZADO"
    assert pipe.mail.enviados == []


@pytest.mark.unit
def test_emitir_se_detiene_si_un_paso_falla(pipe: Pipeline) -> None:
    result = pipe.emitir.execute(EmpresaScope(ruc="0999999999001"), "clave", [factura_payload()])
    assert result.is_failure is True and result.error.code == "ENTITY_NOT_FOUND"
    assert pipe.em.sri.enviados == []


@pytest.mark.unit
def test_enviar_email_a_una_clave_y_destinatario_alterno(pipe: Pipeline) -> None:
    clave = pipe.emitir_una().value.facturas[0].clave_acceso
    pipe.mail.enviados.clear()
    result = pipe.email.execute(pipe.scope, clave_acceso=clave, para="otro@example.com")
    assert result.value.processed == 1
    assert pipe.mail.enviados[0][0].destinatarios[0].correo.valor == "otro@example.com"


@pytest.mark.unit
def test_enviar_email_a_clave_inexistente_es_404(pipe: Pipeline) -> None:
    result = pipe.email.execute(pipe.scope, clave_acceso="9" * 49)
    assert result.error.code == "ENTITY_NOT_FOUND"


@pytest.mark.unit
def test_listar_filtra_pagina_y_calcula_totales(pipe: Pipeline) -> None:
    pipe.emitir.execute(
        pipe.scope, "clave",
        [factura_payload(secuencial="000000015"), factura_payload(secuencial="000000016", fecha_emision="2025-02-10",
                                                                 razon_social_comprador="Juan Ruiz", id_comprador="0999999999")],
    )
    lista = pipe.em.services.listar

    todas = lista.execute(DocumentoReporteFiltrosInput()).unwrap()
    assert todas.total == 2 and todas.total_pages == 1
    assert [f["numero"] for f in todas.items] == ["001-002-000000016", "001-002-000000015"]  # mas reciente primero
    fila = todas.items[1]
    assert (fila["ambiente"], fila["ruc"], fila["sub_15"], fila["iva"], fila["total"], fila["fecha_emision"]) == (
        "PRUEBAS", RUC_EMPRESA, 10.0, 1.5, 11.5, "02-01-2025"
    )
    assert (todas.totales["tot_sub_15"], todas.totales["tot_iva"], todas.totales["tot"]) == (20.0, 3.0, 23.0)

    por_nombre = lista.execute(DocumentoReporteFiltrosInput(emitido_a="ruiz")).unwrap()
    assert [f["emitido_a"] for f in por_nombre.items] == ["Juan Ruiz"]
    por_fecha = lista.execute(
        DocumentoReporteFiltrosInput(fecha_desde="2025-02-01", fecha_hasta="2025-02-28")
    ).unwrap()
    assert por_fecha.total == 1
    por_estado = lista.execute(DocumentoReporteFiltrosInput(estado=("ANULADO",))).unwrap()
    assert por_estado.total == 0 and por_estado.items == []


@pytest.mark.unit
def test_listar_con_ruc_ajeno_o_fecha_invalida_falla(pipe: Pipeline) -> None:
    lista = pipe.em.services.listar
    ajeno = lista.execute(DocumentoReporteFiltrosInput(ruc="0999999999001"))
    assert ajeno.is_failure is True and ajeno.error.code == "ENTITY_NOT_FOUND"
    mala = lista.execute(DocumentoReporteFiltrosInput(fecha_desde="02/01/2025"))
    assert mala.error.code == "DOMAIN_VALIDATION_ERROR"


@pytest.mark.unit
def test_exportar_limita_a_100_dias_y_genera_el_excel(pipe: Pipeline) -> None:
    openpyxl = pytest.importorskip("openpyxl")
    from io import BytesIO

    pipe.emitir_una()
    exportar = pipe.em.services.exportar
    ok = exportar.execute(
        DocumentoReporteFiltrosInput(fecha_desde="2025-01-01", fecha_hasta="2025-03-01")
    ).unwrap()
    assert ok.filename == "Reporte_Factura.xlsx"
    hoja = openpyxl.load_workbook(BytesIO(base64.b64decode(ok.content)))["Facturas"]
    assert [c.value for c in hoja[1]][:3] == ["ambiente", "ruc", "razon_social"]
    assert hoja[2][5].value == "AUTORIZADO" and hoja[2][14].value == 11.5

    largo = exportar.execute(
        DocumentoReporteFiltrosInput(fecha_desde="2025-01-01", fecha_hasta="2025-12-31")
    )
    assert largo.error.message == "No puede exportar mas de 3 meses"
    sin_rango = exportar.execute(DocumentoReporteFiltrosInput())
    assert sin_rango.is_failure is True
