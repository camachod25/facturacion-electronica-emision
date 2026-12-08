from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from src.application.emision.dtos.factura.batch_dto import EmpresaScope
from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveFacturasInput
from src.application.emision.ports.sri_comprobantes_gateway import AutorizacionResult, RecepcionResult
from src.application.logs import context
from src.application.logs.dtos.logs_dto import ListLogsInput
from src.application.logs.ports.logs_repository import LogFiltros
from src.application.logs.use_cases.list_logs import DocumentoTimelineUseCase, ListLogsUseCase
from src.infrastructure.adapters.logging.db_activity_logger import DbActivityLogger
from src.infrastructure.persistence.in_memory.in_memory_logs_repository import InMemoryLogsRepository
from tests.helpers.emision_fixtures import RUC_EMPRESA, Emision, factura_payload


@pytest.fixture
def repo() -> InMemoryLogsRepository:
    return InMemoryLogsRepository()


@pytest.fixture
def logger(repo) -> DbActivityLogger:
    return DbActivityLogger(repo, nivel_minimo="debug")


@pytest.mark.unit
def test_guarda_nivel_evento_modulo_y_funcion_del_llamador(logger, repo) -> None:
    def mi_funcion():
        logger.warning("factura.sri.devuelta", "devuelta", clave_acceso="1" * 49, contexto={"estado": "DEVUELTA"})

    mi_funcion()
    [e] = repo.listar(LogFiltros())
    assert (e.tipo, e.evento, e.modulo, e.funcion) == ("warning", "factura.sri.devuelta", "factura", "mi_funcion")
    assert e.clave_acceso == "1" * 49 and e.contexto == {"estado": "DEVUELTA"} and e.traceback is None


@pytest.mark.unit
def test_error_con_excepcion_guarda_el_traceback(logger, repo) -> None:
    try:
        raise ValueError("boom")
    except ValueError as exc:
        logger.error("x.fallo", "fallo", exc=exc)
    [e] = repo.listar(LogFiltros())
    assert "ValueError: boom" in e.traceback and "Traceback" in e.traceback


@pytest.mark.unit
def test_respeta_el_nivel_minimo(repo) -> None:
    logger = DbActivityLogger(repo, nivel_minimo="warning")
    logger.debug("a.b", "d")
    logger.info("a.b", "i")
    logger.warning("a.b", "w")
    logger.critical("a.b", "c")
    assert [e.tipo for e in repo.listar(LogFiltros(), ascendente=True)] == ["warning", "critical"]


@pytest.mark.unit
def test_agrega_el_contexto_de_la_ejecucion(logger, repo) -> None:
    with context.contexto_log(referencia="req-1"):
        context.set_id_empresa(3)
        logger.info("a.b", "con contexto")
    logger.info("a.b", "sin contexto")
    con, sin = repo.listar(LogFiltros(), ascendente=True)
    assert (con.referencia, con.id_empresa) == ("req-1", 3)
    assert (sin.referencia, sin.id_empresa) == (None, None)


@pytest.mark.unit
def test_un_fallo_al_guardar_nunca_rompe_la_operacion() -> None:
    class Roto(InMemoryLogsRepository):
        def guardar(self, entry):
            raise RuntimeError("bd caida")

    DbActivityLogger(Roto(), nivel_minimo="debug").error("a.b", "no debe lanzar")


@pytest.mark.unit
def test_nivel_minimo_invalido_se_rechaza(repo) -> None:
    with pytest.raises(ValueError):
        DbActivityLogger(repo, nivel_minimo="verbose")


@pytest.mark.unit
def test_filtros_de_consulta(logger, repo) -> None:
    logger.info("factura.xml.generado", "uno", clave_acceso="1" * 49, id_empresa=1)
    logger.error("factura.sri.envio_error", "dos", clave_acceso="2" * 49, id_empresa=2)
    logger.info("anexo.descarga.ok", "tres", id_empresa=1)
    lista = ListLogsUseCase(repository=repo)

    def ids(**kw):
        return [i.mensaje for i in lista.execute(ListLogsInput(ascendente=True, **kw)).unwrap().items]

    assert ids(tipo="error") == ["dos"]
    assert ids(nivel_minimo="error") == ["dos"]
    assert ids(evento="factura.") == ["uno", "dos"]
    assert ids(clave_acceso="1" * 49) == ["uno"]
    assert ids(id_empresa=1) == ["uno", "tres"]
    assert ids(modulo="anexo") == ["tres"]
    assert ids(texto="DOS") == ["dos"]
    hoy = datetime.now().date().isoformat()
    assert len(ids(fecha=hoy)) == 3 and ids(fecha="2000-01-01") == []
    assert len(ids(desde=hoy, hasta=hoy)) == 3  # 'hasta' inclusivo cuando solo trae fecha
    assert ListLogsInput(page=1, tipo="error").to_filtros().tipo == "error"
    with pytest.raises(Exception, match="tipo"):
        ListLogsInput(tipo="otro")


@pytest.mark.unit
def test_paginacion_y_purga(logger, repo) -> None:
    for i in range(55):
        logger.info("a.b", f"m{i}")
    pagina2 = ListLogsUseCase(repository=repo).execute(ListLogsInput(page=2)).unwrap()
    assert (pagina2.total, pagina2.total_pages, len(pagina2.items)) == (55, 2, 5)
    assert repo.purgar(datetime.now() + timedelta(days=1), nivel_maximo="warning") == 55
    assert repo.contar(LogFiltros()) == 0


def _recorrer_emision(em: Emision):
    scope = EmpresaScope(ruc=RUC_EMPRESA)
    em.receive.execute(ReceiveFacturasInput(scope, [factura_payload()]))
    em.create_xml.execute(CreateXMLFacturasInput(scope, "x"))
    em.send_sri.execute(scope)
    em.authorize.execute(scope)
    return em.facturas.listar_por_estado(em.id_empresa)[0].clave_acceso.valor


@pytest.mark.unit
def test_timeline_de_una_factura_cuenta_toda_su_historia(logger, repo) -> None:
    em = Emision(logger=logger)
    clave = _recorrer_emision(em)

    eventos = DocumentoTimelineUseCase(repository=repo).execute(clave).unwrap()
    assert [e.evento for e in eventos] == [
        "factura.recibida", "factura.xml.generado", "factura.sri.enviada", "factura.sri.autorizada",
    ]
    assert all(e.id_empresa == em.id_empresa for e in eventos)
    assert eventos[2].contexto["estado"] == "RECIBIDA"
    # los eventos de lote (sin clave) quedan aparte, con la empresa
    lotes = repo.listar(LogFiltros(evento="factura.", id_empresa=em.id_empresa), limit=100, ascendente=True)
    assert {"factura.recibir.inicio", "factura.recibir.fin", "factura.xml.fin"} <= {e.evento for e in lotes}


@pytest.mark.unit
def test_los_problemas_quedan_en_nivel_warning_o_error_con_su_detalle(logger, repo) -> None:
    em = Emision(logger=logger)
    scope = EmpresaScope(ruc=RUC_EMPRESA)
    em.receive.execute(ReceiveFacturasInput(scope, [factura_payload(), factura_payload(secuencial="000000016", correo_comprador="malo")]))
    em.create_xml.execute(CreateXMLFacturasInput(scope, "x"))
    em.sri.recepcion = RecepcionResult("DEVUELTA", "SECUENCIAL REGISTRADO")
    em.send_sri.execute(scope)
    em.sri.autorizar = lambda *_: (_ for _ in ()).throw(RuntimeError("SRI caido"))
    em.authorize.execute(scope)

    problemas = repo.listar(LogFiltros(nivel_minimo="warning"), limit=100, ascendente=True)
    por_evento = {e.evento: e for e in problemas}
    assert "malo" in por_evento["factura.recibir.error"].mensaje or "correo" in por_evento["factura.recibir.error"].mensaje.lower()
    assert por_evento["factura.recibir.error"].traceback
    assert por_evento["factura.sri.devuelta"].tipo == "warning"
    assert por_evento["factura.sri.devuelta"].contexto["mensaje_sri"] == "SECUENCIAL REGISTRADO"
    assert por_evento["factura.sri.autorizacion_error"].tipo == "error"
    assert "SRI caido" in por_evento["factura.sri.autorizacion_error"].traceback
