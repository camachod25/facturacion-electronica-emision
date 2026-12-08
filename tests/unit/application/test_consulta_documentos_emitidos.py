from __future__ import annotations

import pytest

from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveDocumentosInput
from src.domain.emision.value_objects.contacto import EstadoSri
from src.infrastructure.persistence.db.pg_consulta_documentos_emitidos import PgConsultaDocumentosEmitidos
from src.infrastructure.persistence.db.pg_repository import PgConnectionConfig
from src.infrastructure.persistence.in_memory.in_memory_emision_repository import (
    InMemoryConsultaDocumentosEmitidos,
)
from tests.helpers.emision_fixtures import Emision
from tests.helpers.emision_tipos import TIPOS, TipoCaso, scope_de

tipos = pytest.mark.parametrize("caso", TIPOS, ids=[t.nombre for t in TIPOS])


def _con_documento(caso: TipoCaso, **overrides) -> tuple[Emision, InMemoryConsultaDocumentosEmitidos]:
    em = Emision(spec=caso.spec, repo_cls=caso.repo)
    result = em.receive.execute(ReceiveDocumentosInput(scope_de(em), [caso.payload(**overrides)]))
    assert result.value.processed == 1
    return em, InMemoryConsultaDocumentosEmitidos(repositorios=(em.repo,))


@pytest.mark.unit
def test_sin_documentos_no_hay_documentos() -> None:
    consulta = InMemoryConsultaDocumentosEmitidos(repositorios=(TIPOS[0].repo(),))
    assert consulta.hay_documentos(1, "001") is False


@tipos
@pytest.mark.unit
def test_un_documento_de_cada_tipo_cuenta_para_su_empresa_y_establecimiento(caso: TipoCaso) -> None:
    em, consulta = _con_documento(caso)
    assert consulta.hay_documentos(em.id_empresa, "001") is True


@tipos
@pytest.mark.unit
def test_otro_establecimiento_u_otra_empresa_no_cuenta(caso: TipoCaso) -> None:
    em, consulta = _con_documento(caso)
    assert consulta.hay_documentos(em.id_empresa, "002") is False
    assert consulta.hay_documentos(em.id_empresa + 1, "001") is False


@tipos
@pytest.mark.unit
def test_filtra_por_punto_de_emision_y_ambiente_cuando_se_dan(caso: TipoCaso) -> None:
    em, consulta = _con_documento(caso)  # los payloads de prueba usan pto_emi "002" y ambiente 1
    assert consulta.hay_documentos(em.id_empresa, "001", pto_emi="002", ambiente=1) is True
    assert consulta.hay_documentos(em.id_empresa, "001", pto_emi="003") is False
    assert consulta.hay_documentos(em.id_empresa, "001", pto_emi="002", ambiente=2) is False
    assert consulta.hay_documentos(em.id_empresa, "001", ambiente=2) is False


@tipos
@pytest.mark.unit
def test_un_documento_rechazado_tambien_cuenta(caso: TipoCaso) -> None:
    em, consulta = _con_documento(caso)
    [doc] = em.repo.listar_por_estado(em.id_empresa)
    doc.estado_sri = EstadoSri("RECHAZADO")
    assert consulta.hay_documentos(em.id_empresa, "001") is True


@pytest.mark.unit
def test_recorre_los_repositorios_de_todos_los_tipos() -> None:
    vacios = [caso.repo() for caso in TIPOS[:-1]]
    em, _ = _con_documento(TIPOS[-1])
    consulta = InMemoryConsultaDocumentosEmitidos(repositorios=(*vacios, em.repo))
    assert consulta.hay_documentos(em.id_empresa, "001") is True


class _CursorSql:
    def __init__(self, filas: list[tuple]) -> None:
        self.filas = filas
        self.sql = ""
        self.params: tuple = ()

    def execute(self, sql: str, params: tuple) -> None:
        self.sql, self.params = sql, params

    def fetchall(self) -> list[tuple]:
        return self.filas

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class _ConexionSql:
    def __init__(self, cursor: _CursorSql) -> None:
        self.cursor_ = cursor

    def cursor(self) -> _CursorSql:
        return self.cursor_

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _pg(monkeypatch: pytest.MonkeyPatch, filas: list[tuple]) -> tuple[PgConsultaDocumentosEmitidos, _CursorSql]:
    repo = PgConsultaDocumentosEmitidos(PgConnectionConfig("h", 5432, "d", "u", "p"))
    cursor = _CursorSql(filas)
    monkeypatch.setattr(repo, "_connect", lambda: _ConexionSql(cursor))
    return repo, cursor


@pytest.mark.unit
def test_pg_consulta_las_seis_tablas_con_parametros_enlazados(monkeypatch: pytest.MonkeyPatch) -> None:
    repo, cursor = _pg(monkeypatch, [(False,)] * 6)

    assert repo.hay_documentos(7, "001", pto_emi="002", ambiente=1) is False

    for tabla in ("cab_facturas", "cab_notas_credito", "cab_notas_debito", "cab_retenciones",
                  "cab_liquidaciones", "cab_guias_remision"):
        assert tabla in cursor.sql
    assert cursor.sql.count("UNION ALL") == 5
    assert "'001'" not in cursor.sql and "7" not in cursor.sql.replace("%s", "")
    assert cursor.params == (7, "001", "002", 1) * 6


@pytest.mark.unit
def test_pg_consulta_sin_filtros_de_punto_ni_ambiente(monkeypatch: pytest.MonkeyPatch) -> None:
    repo, cursor = _pg(monkeypatch, [(False,), (False,), (True,), (False,), (False,), (False,)])

    assert repo.hay_documentos(7, "001") is True
    assert "pto_emi" not in cursor.sql and "ambiente" not in cursor.sql
    assert cursor.params == (7, "001") * 6
