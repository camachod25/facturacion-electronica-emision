from __future__ import annotations

from dataclasses import dataclass

import psycopg2.errors
import pytest

from src.domain.errors.domain_errors import DomainValidationError, EntityNotFoundError
from src.domain.establecimientos.entities.establecimiento import Establecimiento as EmpresaEstablecimiento
from src.domain.establecimientos.value_objects.alias import AliasEstablecimiento
from src.domain.establecimientos.value_objects.codigo import CodigoEstablecimiento
from src.domain.establecimientos.value_objects.direccion import DireccionEstablecimiento
from src.domain.puntos_emision.entities.punto_emision import PuntoEmision
from src.domain.puntos_emision.value_objects.ambiente import AmbientePuntoEmision
from src.domain.puntos_emision.value_objects.codigo import CodigoPuntoEmision
from src.domain.puntos_emision.value_objects.secuenciales import SecuencialPuntoEmision
from src.infrastructure.persistence.db.pg_repository import (
    PgConnectionConfig,
    PgEmpresasRepository,
    PgEstablecimientosRepository,
    PgPuntosEmisionRepository,
)


@dataclass
class _CursorState:
    rows: list[tuple]
    description: list[tuple]
    rowcount: int = 1


class _FakeCursor:
    def __init__(self, states: list[_CursorState]) -> None:
        self._states = states
        self.description: list[tuple] = []
        self.rowcount = 0
        self._current_rows: list[tuple] = []

    def execute(self, sql: str, params: tuple | None = None) -> None:
        state = self._states.pop(0)
        self.description = state.description
        self.rowcount = state.rowcount
        self._current_rows = list(state.rows)

    def fetchone(self):
        if not self._current_rows:
            return None
        return self._current_rows.pop(0)

    def fetchall(self):
        rows = list(self._current_rows)
        self._current_rows.clear()
        return rows

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeConnection:
    def __init__(self, states: list[_CursorState]) -> None:
        self._states = states

    def cursor(self):
        return _FakeCursor(self._states)

    def commit(self) -> None:
        return None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def _config() -> PgConnectionConfig:
    return PgConnectionConfig(
        host="localhost",
        port=5432,
        dbname="test",
        user="user",
        password="pass",
    )


@pytest.mark.unit
def test_pg_empresas_repository_listar_mapea_registros(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = PgEmpresasRepository(_config())
    state = _CursorState(
        rows=[
            (
                1, "1790011674001", "Empresa Uno SA", "Quito", "/certs/uno.p12", "/logos/uno.png",
                "022222222", "empresa1@example.com", "Empresa Uno", "123", "SI", "RIMPE", 1, "NO"
            )
        ],
        description=[
            ("id",), ("ruc",), ("razon_social",), ("direccion_matriz",), ("firma_elec",), ("logo",),
            ("telefono",), ("correo",), ("nombre_comercial",), ("contribuyente_especial",), ("obligado_contabilidad",),
            ("contribuyente_rimpe",), ("agente_retencion",), ("gran_contribuyente",),
        ],
    )
    monkeypatch.setattr(repo, "_connect", lambda: _FakeConnection([state]))

    rows = repo.listar()
    assert len(rows) == 1
    assert str(rows[0].ruc) == "1790011674001"
    assert str(rows[0].razon_social) == "Empresa Uno SA"


@pytest.mark.unit
def test_pg_establecimientos_repository_obtener_por_clave_natural(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = PgEstablecimientosRepository(_config())
    state = _CursorState(
        rows=[(1, 20, "001", "Matriz", "Centro", False)],
        description=[("id",), ("id_empresa",), ("establecimiento",), ("alias",), ("direccion",), ("activo",)],
    )
    monkeypatch.setattr(repo, "_connect", lambda: _FakeConnection([state]))

    item = repo.obtener(id_empresa=20, establecimiento="001")
    assert item is not None
    assert item.id_empresa == 20
    assert str(item.establecimiento) == "001"
    assert item.activo is False


@pytest.mark.unit
def test_pg_puntos_emision_repository_traduce_la_violacion_de_unicidad(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = PgPuntosEmisionRepository(_config())

    def _carrera(self, punto):
        raise psycopg2.errors.UniqueViolation("duplicate key value violates unique constraint")

    monkeypatch.setattr(PgPuntosEmisionRepository, "_guardar", _carrera)

    with pytest.raises(DomainValidationError, match="Ya existe un punto de emisión"):
        repo.upsert(object())


@pytest.mark.unit
def test_pg_puntos_emision_repository_obtener_mapea_entidad(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = PgPuntosEmisionRepository(_config())
    state = _CursorState(
        rows=[(1, 30, "001", 1, 2, 3, 4, 5, 6, True, 1, "Caja principal")],
        description=[
            ("id",), ("id_establecimiento",), ("punto_emision",), ("factura",), ("nota_deb",), ("nota_cred",),
            ("comp_ret",), ("liq_com",), ("guia_rem",), ("activo",), ("ambiente",), ("info_adicional",),
        ],
    )
    monkeypatch.setattr(repo, "_connect", lambda: _FakeConnection([state]))

    item = repo.obtener(id_establecimiento=30, punto_emision="001")
    assert item is not None
    assert item.id_establecimiento == 30
    assert item.factura.valor == 1
    assert item.info_adicional is not None


def _establecimiento(id_: int | None, codigo: str = "002") -> EmpresaEstablecimiento:
    return EmpresaEstablecimiento(
        id=id_,
        id_empresa=20,
        establecimiento=CodigoEstablecimiento(codigo),
        alias=AliasEstablecimiento("Matriz"),
        direccion=DireccionEstablecimiento("Centro"),
    )


_COLUMNAS_ESTAB = [("id",), ("id_empresa",), ("establecimiento",), ("alias",), ("direccion",), ("activo",)]


@pytest.mark.unit
def test_pg_establecimientos_upsert_con_id_actualiza_esa_fila_y_puede_cambiar_el_codigo(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = PgEstablecimientosRepository(_config())
    sentencias: list[str] = []

    class _Registro(_FakeCursor):
        def execute(self, sql: str, params: tuple | None = None) -> None:
            sentencias.append(sql)
            super().execute(sql, params)

    class _Conn(_FakeConnection):
        def cursor(self):
            return _Registro(self._states)

    actualizada = _CursorState(rows=[(5, 20, "002", "Matriz", "Centro", True)], description=_COLUMNAS_ESTAB)
    monkeypatch.setattr(repo, "_connect", lambda: _Conn([actualizada]))

    guardado, inserted = repo.upsert(_establecimiento(5, "002"))

    assert inserted is False and guardado.id == 5 and str(guardado.establecimiento) == "002"
    assert len(sentencias) == 1 and "UPDATE establecimientos" in sentencias[0] and "WHERE id = " in sentencias[0]


@pytest.mark.unit
def test_pg_establecimientos_upsert_con_id_inexistente_inserta(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = PgEstablecimientosRepository(_config())
    sin_filas = _CursorState(rows=[], description=_COLUMNAS_ESTAB)
    insertada = _CursorState(
        rows=[(9, 20, "002", "Matriz", "Centro", True, True)], description=[*_COLUMNAS_ESTAB, ("inserted",)]
    )
    estados = [sin_filas, insertada]
    monkeypatch.setattr(repo, "_connect", lambda: _FakeConnection(estados))

    guardado, inserted = repo.upsert(_establecimiento(5, "002"))

    assert inserted is True and guardado.id == 9


@pytest.mark.unit
def test_pg_establecimientos_upsert_traduce_la_violacion_de_unicidad(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = PgEstablecimientosRepository(_config())

    class _Falla(_FakeCursor):
        def execute(self, sql: str, params: tuple | None = None) -> None:
            raise psycopg2.errors.UniqueViolation("uq_estab_empresa")

    class _Conn(_FakeConnection):
        def cursor(self):
            return _Falla([])

    monkeypatch.setattr(repo, "_connect", lambda: _Conn([]))

    with pytest.raises(DomainValidationError, match="Ya existe un establecimiento"):
        repo.upsert(_establecimiento(5, "002"))


def _punto(id_: int | None, codigo: str = "002") -> PuntoEmision:
    return PuntoEmision(
        id=id_,
        id_establecimiento=30,
        punto_emision=CodigoPuntoEmision(codigo),
        factura=SecuencialPuntoEmision(7),
        nota_deb=SecuencialPuntoEmision(0),
        nota_cred=SecuencialPuntoEmision(0),
        comp_ret=SecuencialPuntoEmision(0),
        liq_com=SecuencialPuntoEmision(0),
        guia_rem=SecuencialPuntoEmision(0),
        activo=True,
        ambiente=AmbientePuntoEmision(1),
    )


_COLUMNAS_PUNTO = [
    ("id",), ("id_establecimiento",), ("punto_emision",), ("factura",), ("nota_deb",), ("nota_cred",),
    ("comp_ret",), ("liq_com",), ("guia_rem",), ("activo",), ("ambiente",), ("info_adicional",), ("inserted",),
]


def _conexion_que_registra(sentencias: list[tuple[str, object]], estados: list[_CursorState]):
    class _Registro(_FakeCursor):
        def execute(self, sql: str, params: tuple | None = None) -> None:
            sentencias.append((sql, params))
            super().execute(sql, params)

    class _Conn(_FakeConnection):
        def cursor(self):
            return _Registro(self._states)

    return lambda: _Conn(estados)


@pytest.mark.unit
def test_pg_puntos_upsert_con_id_actualiza_esa_fila_y_puede_cambiar_el_codigo(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = PgPuntosEmisionRepository(_config())
    sentencias: list[tuple[str, object]] = []
    existente = _CursorState(rows=[(5,)], description=[("id",)])
    actualizado = _CursorState(
        rows=[(5, 30, "002", 7, 0, 0, 0, 0, 0, True, 1, None, False)], description=_COLUMNAS_PUNTO
    )
    monkeypatch.setattr(repo, "_connect", _conexion_que_registra(sentencias, [existente, actualizado]))

    guardado, inserted = repo.upsert(_punto(5, "002"))

    assert inserted is False and guardado.id == 5 and str(guardado.punto_emision) == "002"
    assert "WHERE id = %(id)s" in sentencias[0][0]
    update = sentencias[1][0]
    assert "punto_emision = %(punto_emision)s" in update and "WHERE id = %(id_existente)s" in update
    assert sentencias[1][1]["id_existente"] == 5


@pytest.mark.unit
def test_pg_puntos_upsert_nunca_baja_un_contador_aunque_haya_emitido_otro_proceso(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = PgPuntosEmisionRepository(_config())
    sentencias: list[tuple[str, object]] = []
    existente = _CursorState(rows=[(5,)], description=[("id",)])
    actualizado = _CursorState(
        rows=[(5, 30, "002", 7, 0, 0, 0, 0, 0, True, 1, None, False)], description=_COLUMNAS_PUNTO
    )
    monkeypatch.setattr(repo, "_connect", _conexion_que_registra(sentencias, [existente, actualizado]))

    repo.upsert(_punto(None, "002"))

    update = sentencias[1][0]
    for tipo in ("factura", "nota_deb", "nota_cred", "comp_ret", "liq_com", "guia_rem"):
        assert f"{tipo} = GREATEST({tipo}, %({tipo})s)" in update


@pytest.mark.unit
def test_pg_reservar_secuencial_es_un_unico_update_atomico_con_returning(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = PgPuntosEmisionRepository(_config())
    sentencias: list[tuple[str, object]] = []
    estados = [_CursorState(rows=[(16,)], description=[("factura",)])]
    monkeypatch.setattr(repo, "_connect", _conexion_que_registra(sentencias, estados))

    numero = repo.reservar_secuencial(5, "factura")

    assert numero == 16 and len(sentencias) == 1
    sql, params = sentencias[0]
    assert "UPDATE puntos_emision" in sql and "factura = factura + 1" in sql and "RETURNING factura" in sql
    assert "WHERE id = %s" in sql and "factura < %s" in sql
    assert tuple(params) == (5, 999_999_999)


@pytest.mark.unit
@pytest.mark.parametrize("tipo", ["inventado", "", None, 5, "factura; DROP TABLE x"])
def test_pg_reservar_secuencial_rechaza_un_tipo_fuera_de_la_lista_sin_ejecutar_sql(
    monkeypatch: pytest.MonkeyPatch, tipo
) -> None:
    repo = PgPuntosEmisionRepository(_config())
    sentencias: list[tuple[str, object]] = []
    monkeypatch.setattr(repo, "_connect", _conexion_que_registra(sentencias, []))

    with pytest.raises(DomainValidationError):
        repo.reservar_secuencial(5, tipo)

    assert sentencias == []


@pytest.mark.unit
def test_pg_reservar_secuencial_distingue_agotado_de_inexistente(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = PgPuntosEmisionRepository(_config())
    sentencias: list[tuple[str, object]] = []
    agotado = [
        _CursorState(rows=[], description=[("factura",)]),
        _CursorState(rows=[(999_999_999,)], description=[("factura",)]),
    ]
    monkeypatch.setattr(repo, "_connect", _conexion_que_registra(sentencias, agotado))

    with pytest.raises(DomainValidationError, match="Se agotó la numeración"):
        repo.reservar_secuencial(5, "factura")
    assert len(sentencias) == 2 and sentencias[1][0].lstrip().upper().startswith("SELECT")

    inexistente = [_CursorState(rows=[], description=[("factura",)]), _CursorState(rows=[], description=[("factura",)])]
    monkeypatch.setattr(repo, "_connect", _conexion_que_registra([], inexistente))
    with pytest.raises(EntityNotFoundError):
        repo.reservar_secuencial(99, "factura")
