"""Upserts contra el esquema real de produccion, que no tiene UNIQUE(punto_emision).

Regresion: emitir la factura 000004322 fallaba con "there is no unique or exclusion constraint matching the
ON CONFLICT specification" al actualizar el contador del punto de emision.
"""
from __future__ import annotations

from dataclasses import replace

import psycopg2

from src.infrastructure.persistence.db.pg_repository import (
    PgPuntosEmisionRepository,
)
from tests.integration.conftest import CONFIG


def _filas(sql, params=()):
    with psycopg2.connect(host=CONFIG.host, port=CONFIG.port, dbname=CONFIG.dbname, user=CONFIG.user, password=CONFIG.password) as c:
        with c.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()


def test_punto_emision_actualiza_contador_y_crea_nuevo_sin_on_conflict(pg):
    _filas("INSERT INTO cat_ambientes (codigo, nombre) VALUES (2, 'PRODUCCION') ON CONFLICT DO NOTHING RETURNING 1")
    repo = PgPuntosEmisionRepository(CONFIG)
    existente = repo.listar(punto_emision="002", ambiente=1, limit=1)[0]

    actualizado, inserted = repo.upsert(replace(existente, factura=type(existente.factura)(4322)))
    assert inserted is False
    assert actualizado.id == existente.id
    assert actualizado.factura.valor == 4322
    assert _filas("SELECT count(*) FROM puntos_emision WHERE punto_emision = '002'") == [(1,)]

    # Otro punto en el mismo establecimiento y otro ambiente (la base permite uno por estab+ambiente)
    nuevo, inserted = repo.upsert(replace(existente, id=None, punto_emision=type(existente.punto_emision)("100"),
                                          ambiente=type(existente.ambiente)(2)))
    assert inserted is True
    assert nuevo.id != existente.id


