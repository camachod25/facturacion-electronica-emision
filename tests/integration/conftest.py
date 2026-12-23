"""Fixtures de integracion contra Postgres real.

Se ejecutan solo si TEST_DB_NAME apunta a una base DESCARTABLE (su nombre debe contener 'test' o 'tmp'),
porque cada test vacia las tablas de emision. Crear la base con db/esquema_emision.sql y
db/catalogos_sri.sql.
"""
from __future__ import annotations

import os
from types import SimpleNamespace

import pytest

from src.infrastructure.persistence.db.pg_repository import PgConnectionConfig, psycopg2

_NOMBRE = os.getenv("TEST_DB_NAME", "")

if not _NOMBRE or psycopg2 is None:
    collect_ignore_glob = ["test_pg_*.py"]
elif "test" not in _NOMBRE and "tmp" not in _NOMBRE:
    collect_ignore_glob = ["test_pg_*.py"]

CONFIG = (
    PgConnectionConfig(
        host=os.getenv("TEST_DB_HOST", "localhost"),
        port=int(os.getenv("TEST_DB_PORT", "5432")),
        dbname=_NOMBRE,
        user=os.getenv("TEST_DB_USER", "postgres"),
        password=os.getenv("TEST_DB_PASSWORD", ""),
    )
    if _NOMBRE
    else None
)

_TABLAS_EMISION = [
    "impuestos_detalles_facturas", "detalles_adicionales_facturas", "det_facturas", "pagos_facturas",
    "retenciones_facturas", "info_adicional_facturas", "cab_facturas",
    "impuestos_detalles_notas_credito", "detalles_adicionales_notas_credito", "det_notas_credito",
    "info_adicional_notas_credito", "cab_notas_credito",
    "impuestos_notas_debito", "pagos_notas_debito", "motivos_nota_debito", "info_adicional_notas_debito",
    "cab_notas_debito",
    "impuestos_reembolsos_liquidaciones", "reembolsos_liquidaciones", "impuestos_detalles_liquidaciones",
    "detalles_adicionales_liquidaciones", "det_liquidaciones", "pagos_liquidaciones",
    "info_adicional_liquidaciones", "cab_liquidaciones",
    "impuestos_reembolsos_doc_sustento", "reembolsos_doc_sustento", "impuestos_doc_sustento",
    "retenciones_doc_sustento", "pagos_doc_sustento", "docs_sustento_retenciones",
    "info_adicional_retenciones", "cab_retenciones",
    "detalles_adicionales_destinatarios_guia_rem", "det_destinatarios_guia_rem", "destinatarios_guia_remision",
    "info_adicional_guias_remision", "cab_guias_remision",
    "puntos_emision", "establecimientos", "empresas", "logs",
]


@pytest.fixture
def pg():
    """Base vacia con catalogos minimos y una empresa/establecimiento/punto de emision."""
    conn = psycopg2.connect(
        host=CONFIG.host, port=CONFIG.port, dbname=CONFIG.dbname, user=CONFIG.user, password=CONFIG.password
    )
    with conn, conn.cursor() as cur:
        for tabla in _TABLAS_EMISION:
            cur.execute(f"DELETE FROM {tabla}")
        cur.execute(
            """DELETE FROM cat_ambientes; INSERT INTO cat_ambientes (codigo, nombre) VALUES (1, 'PRUEBAS');
               INSERT INTO cat_tipo_comprobantes (codigo, nombre) VALUES ('01','FACTURA'),('04','NOTA DE CREDITO'),('05','NOTA DE DEBITO'),('03','LIQUIDACION'),('07','RETENCION'),('06','GUIA DE REMISION')
                   ON CONFLICT DO NOTHING;
               INSERT INTO cat_tipo_emision (codigo, descripcion) VALUES (1, 'NORMAL') ON CONFLICT DO NOTHING;
               INSERT INTO cat_tipo_identificacion (codigo, nombre) VALUES ('05', 'CEDULA') ON CONFLICT DO NOTHING;
               INSERT INTO cat_impuestos (codigo, impuesto) VALUES (2, 'IVA') ON CONFLICT DO NOTHING;
               INSERT INTO cat_tarifa_iva (codigo, porcentaje, descripcion) VALUES (4, 15, 'IVA 15%') ON CONFLICT DO NOTHING;
               INSERT INTO cat_impuestos_retencion (codigo, descripcion) VALUES (1,'RENTA'),(2,'IVA') ON CONFLICT DO NOTHING;
               INSERT INTO cat_formas_pago (codigo, nombre) VALUES ('01', 'SIN UTILIZACION') ON CONFLICT DO NOTHING;"""
        )
        cur.execute(
            """INSERT INTO empresas (ruc, razon_social, direccion_matriz, firma_elec, logo)
               VALUES ('1790011674001','EMP','DIR','/f.p12','/l.png') RETURNING id"""
        )
        id_empresa = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO establecimientos (id_empresa, establecimiento, alias, direccion) VALUES (%s,'001','E','D') RETURNING id",
            (id_empresa,),
        )
        cur.execute("INSERT INTO puntos_emision (id_establecimiento, punto_emision, ambiente) VALUES (%s,'002',1)", (cur.fetchone()[0],))
    conn.close()
    return SimpleNamespace(config=CONFIG, id_empresa=id_empresa)
