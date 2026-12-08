"""Pruebas contra Postgres real. Requieren una BD vacia con el esquema (db/esquema_emision.sql).

    TEST_DB_NAME=sf_tmp TEST_DB_HOST=localhost TEST_DB_PORT=5432 TEST_DB_USER=.. TEST_DB_PASSWORD=.. pytest -m integration
"""
from __future__ import annotations

import pytest

from src.application.emision.dtos.factura.upsert_factura_dto import UpsertFacturaInput
from src.application.emision.ports.emision_repository import DocumentoFiltros
from src.domain.emision.value_objects.contacto import EstadoSri
from src.domain.errors.domain_errors import EntityNotFoundError
from src.infrastructure.persistence.db.pg_emision_repository import PgEmisionRepository
from tests.helpers.emision_fixtures import factura_payload

pytestmark = pytest.mark.integration

CLAVE = "1" * 49


@pytest.fixture
def repo(pg):
    repo = PgEmisionRepository(pg.config)
    repo.id_empresa = pg.id_empresa
    return repo


def _factura(repo, **kw):
    return UpsertFacturaInput.from_payload(factura_payload(**kw), empresa=repo.id_empresa).to_domain(CLAVE)


def test_upsert_obtener_y_reemplazo_de_hijos(repo) -> None:
    guardada, creada = repo.upsert(_factura(repo))
    assert creada is True and guardada.id is not None
    leida = repo.obtener(clave_acceso=CLAVE)
    assert leida.detalles[0].impuestos[0].valor.valor == 1.5
    assert leida.detalles[0].detalles_adicionales[0].nombre == "Color"
    assert leida.pagos[0].total.valor == 11.5 and leida.info_adicional[0].valor == "Gracias"

    otra = _factura(repo, secuencial="000000015")
    otra.detalles = otra.detalles[:0]
    again, creada = repo.upsert(otra)
    assert creada is False and again.id == guardada.id and again.detalles == []


def test_actualizar_estado_y_conservar_xml_al_recibir_de_nuevo(repo) -> None:
    f, _ = repo.upsert(_factura(repo))
    f.estado_sri = EstadoSri("AUTORIZADO")
    f.xml_autorizado = "/x_aut.xml"
    f.mensaje_sri = "OK"
    repo.actualizar_estado(f)
    repo.upsert(_factura(repo))  # llega de nuevo como PENDIENTE
    leida = repo.obtener(clave_acceso=CLAVE)
    assert leida.estado_sri.valor == "PENDIENTE"
    assert (leida.xml_autorizado, leida.mensaje_sri) == ("/x_aut.xml", "OK")


def test_listar_por_estado_y_alcance_por_empresa(repo) -> None:
    repo.upsert(_factura(repo, estado_consolidacion="P"))
    assert len(repo.listar_por_estado(repo.id_empresa, estados=("PENDIENTE",))) == 1
    assert repo.listar_por_estado(repo.id_empresa, estados=("AUTORIZADO",)) == []
    assert len(repo.listar_por_estado(repo.id_empresa, estado_consolidacion="P")) == 1
    assert repo.obtener(clave_acceso=CLAVE, empresas=(repo.id_empresa + 999,)) is None


def test_reporte_contar_y_totales(repo) -> None:
    repo.upsert(_factura(repo))
    filtros = DocumentoFiltros(empresas=(repo.id_empresa,))
    [fila] = repo.reporte(filtros)
    assert (fila["ambiente"], fila["numero"], fila["fecha_emision"]) == ("PRUEBAS", "001-002-000000015", "02-01-2025")
    assert (fila["sub_15"], fila["iva"], fila["total"]) == (10.0, 1.5, 11.5)
    assert repo.contar(filtros) == 1
    t = repo.totales(filtros)
    assert (t["tot_sub_15"], t["tot_iva"], t["tot"]) == (10.0, 1.5, 11.5)
    assert repo.contar(DocumentoFiltros(empresas=(repo.id_empresa,), emitido_a="zzz")) == 0


def test_eliminar(repo) -> None:
    repo.upsert(_factura(repo))
    repo.eliminar(clave_acceso=CLAVE)
    assert repo.obtener(clave_acceso=CLAVE) is None
    with pytest.raises(EntityNotFoundError):
        repo.eliminar(clave_acceso=CLAVE)


def test_logs_repo_guarda_filtra_y_purga(pg) -> None:
    repo_cfg = pg.config
    from datetime import datetime, timedelta

    from src.application.logs.ports.logs_repository import LogFiltros
    from src.domain.logs.entities.log_entry import LogEntry
    from src.infrastructure.persistence.db.pg_logs_repository import PgLogsRepository

    logs = PgLogsRepository(repo_cfg)
    logs.purgar(datetime.now() + timedelta(days=1))
    ahora = datetime.now()
    guardado = logs.guardar(
        LogEntry(tipo="error", mensaje="falló 100%_ok", modulo="factura", fecha=ahora, funcion="f", traceback="tb",
                 evento="factura.sri.envio_error", clave_acceso=CLAVE, id_empresa=1,
                 referencia="ref", contexto={"estado": "DEVUELTA", "ñ": 1})
    )
    logs.guardar(LogEntry(tipo="info", mensaje="otro", modulo="anexo", fecha=ahora, evento="anexo.ok"))
    assert guardado.id is not None

    [e] = logs.listar(LogFiltros(clave_acceso=CLAVE))
    assert (e.contexto, e.traceback, e.referencia) == ({"estado": "DEVUELTA", "ñ": 1}, "tb", "ref")
    assert logs.contar(LogFiltros(evento="factura.")) == 1
    assert logs.contar(LogFiltros(nivel_minimo="error")) == 1
    assert logs.contar(LogFiltros(texto="100%_")) == 1  # % y _ se escapan, no son comodines
    assert logs.contar(LogFiltros(texto="%")) == 1
    assert logs.contar(LogFiltros(desde=ahora - timedelta(minutes=1), hasta=ahora + timedelta(minutes=1))) == 2
    assert logs.purgar(ahora + timedelta(days=1), nivel_maximo="info") == 1
    assert logs.contar(LogFiltros()) == 1
