"""Columna empresas.firma_clave_cifrada contra Postgres real."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.domain.empresas.value_objects.telefono import TelefonoEmpresa
from src.domain.errors.domain_errors import EntityNotFoundError
from src.infrastructure.persistence.db.pg_repository import PgEmpresasRepository
from tests.integration.conftest import CONFIG

TOKEN = "gAAAA-token"
RUC = "1790011674001"


@pytest.fixture
def repo(pg) -> PgEmpresasRepository:
    return PgEmpresasRepository(CONFIG)


def test_guardar_y_leer_clave_cifrada(repo, pg) -> None:
    repo.guardar_clave_firma(pg.id_empresa, TOKEN)
    assert repo.obtener(ruc=RUC).firma_clave_cifrada == TOKEN
    assert repo.listar(ruc=RUC)[0].firma_clave_cifrada == TOKEN


def test_upsert_general_no_borra_la_clave(repo, pg) -> None:
    repo.guardar_clave_firma(pg.id_empresa, TOKEN)
    empresa = repo.obtener(ruc=RUC)
    guardada, inserted = repo.upsert(replace(empresa, firma_clave_cifrada=None, telefono=TelefonoEmpresa("022999999")))
    assert inserted is False and guardada.firma_clave_cifrada == TOKEN
    assert repo.obtener(ruc=RUC).firma_clave_cifrada == TOKEN


def test_upsert_de_empresa_nueva_no_trae_clave(repo, pg) -> None:
    empresa = repo.obtener(ruc=RUC)
    nueva, inserted = repo.upsert(replace(empresa, id=None, ruc=type(empresa.ruc)("0990011674001"),
                                          firma_clave_cifrada=TOKEN))
    assert inserted is True and nueva.firma_clave_cifrada is None


def test_guardar_none_borra(repo, pg) -> None:
    repo.guardar_clave_firma(pg.id_empresa, TOKEN)
    repo.guardar_clave_firma(pg.id_empresa, None)
    assert repo.obtener(ruc=RUC).firma_clave_cifrada is None


def test_empresa_inexistente(repo, pg) -> None:
    with pytest.raises(EntityNotFoundError):
        repo.guardar_clave_firma(pg.id_empresa + 9999, TOKEN)
