"""Reproceso automatico: retoma los comprobantes que se quedaron a medio camino (enviar SRI -> validar -> correo)."""
from __future__ import annotations

import pytest

from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveFacturasInput
from src.application.emision.use_cases.reprocesar_pendientes import ReprocesarPendientesEmpresaUseCase
from src.application.emision.ports.sri_comprobantes_gateway import RecepcionResult
from tests.helpers.emision_fixtures import RUC_EMPRESA, factura_payload
from tests.unit.application.test_emision_flujo_completo import Pipeline


@pytest.fixture
def pipe() -> Pipeline:
    return Pipeline()


def _dejar_con_xml(pipe: Pipeline) -> str:
    """Lo que hace el cliente: recibir + crear XML. Queda XML_GENERADO, sin enviar al SRI."""
    pipe.em.receive.execute(ReceiveFacturasInput(pipe.scope, [factura_payload(estado_consolidacion="P")])).unwrap()
    pipe.em.create_xml.execute(CreateXMLFacturasInput(pipe.scope, "clave")).unwrap()
    [doc] = pipe.em.repo.listar_por_estado(pipe.em.id_empresa)
    assert doc.estado_sri.valor == "XML_GENERADO"
    return doc.clave_acceso.valor


def _reproceso(pipe: Pipeline) -> ReprocesarPendientesEmpresaUseCase:
    return ReprocesarPendientesEmpresaUseCase(servicios={"facturas": pipe.em.services})


@pytest.mark.unit
def test_retoma_una_factura_con_xml_hasta_el_correo(pipe: Pipeline) -> None:
    clave = _dejar_con_xml(pipe)

    salida = _reproceso(pipe).execute(RUC_EMPRESA).unwrap()

    t = salida.por_tipo["facturas"]
    assert (t.enviados_sri, t.validados_sri, t.correos, t.errores) == (1, 1, 1, 0)
    assert pipe.em.repo.obtener(clave_acceso=clave).estado_sri.valor == "AUTORIZADO"
    assert len(pipe.mail.enviados) == 1


@pytest.mark.unit
def test_no_reenvia_el_correo_en_la_siguiente_corrida(pipe: Pipeline) -> None:
    _dejar_con_xml(pipe)
    reproceso = _reproceso(pipe)

    reproceso.execute(RUC_EMPRESA).unwrap()
    segunda = reproceso.execute(RUC_EMPRESA).unwrap()

    assert len(pipe.mail.enviados) == 1
    assert segunda.por_tipo["facturas"].correos == 0


@pytest.mark.unit
def test_no_reenvia_lo_que_la_emision_normal_ya_envio(pipe: Pipeline) -> None:
    pipe.emitir_una().unwrap()
    assert len(pipe.mail.enviados) == 1

    _reproceso(pipe).execute(RUC_EMPRESA).unwrap()

    assert len(pipe.mail.enviados) == 1


@pytest.mark.unit
def test_reintenta_el_correo_si_fallo(pipe: Pipeline) -> None:
    _dejar_con_xml(pipe)
    original = pipe.mail.send_mail

    def falla(*a, **k):
        raise RuntimeError("smtp caido")

    pipe.mail.send_mail = falla
    primera = _reproceso(pipe).execute(RUC_EMPRESA).unwrap()
    assert primera.por_tipo["facturas"].correos == 0 and primera.errores == 1

    pipe.mail.send_mail = original
    segunda = _reproceso(pipe).execute(RUC_EMPRESA).unwrap()
    assert segunda.por_tipo["facturas"].correos == 1 and len(pipe.mail.enviados) == 1


@pytest.mark.unit
def test_una_devuelta_no_envia_correo_y_se_cuenta_sin_detener_el_proceso(pipe: Pipeline) -> None:
    _dejar_con_xml(pipe)
    pipe.em.sri.recepcion = RecepcionResult("DEVUELTA", "CLAVE ACCESO REGISTRADA")
    pipe.em.sri.autorizar = lambda clave, amb: (_ for _ in ()).throw(RuntimeError("sri sin respuesta"))

    salida = _reproceso(pipe).execute(RUC_EMPRESA).unwrap()

    t = salida.por_tipo["facturas"]
    assert t.enviados_sri == 1 and t.validados_sri == 0 and t.correos == 0 and t.errores == 1
    assert pipe.mail.enviados == []


@pytest.mark.unit
def test_sin_documentos_pendientes_no_hace_nada(pipe: Pipeline) -> None:
    salida = _reproceso(pipe).execute(RUC_EMPRESA).unwrap()
    assert salida.errores == 0 and salida.por_tipo["facturas"].enviados_sri == 0
