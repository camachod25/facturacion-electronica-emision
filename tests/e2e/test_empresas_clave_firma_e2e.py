"""PUT /api/empresas/<ruc>/firma con guardar_clave y DELETE /api/empresas/<ruc>/firma/clave."""
from __future__ import annotations

import base64
from types import SimpleNamespace

import pytest
from cryptography.fernet import Fernet

import src.infrastructure.http.routes.empresas_routes as empresas_routes
from src.application.empresas.dtos.upsert_empresas_dto import UpsertEmpresaInput
from src.application.empresas.use_cases.eliminar_clave_firma import EliminarClaveFirmaUseCase
from src.application.empresas.use_cases.get_empresa import GetEmpresaUseCase
from src.application.empresas.use_cases.subir_firma import SubirFirmaEmpresaUseCase
from src.application.empresas.use_cases.upsert_empresa import UpsertEmpresaUseCase
from src.application.logs.ports.activity_logger import NullActivityLogger
from src.infrastructure.adapters.cifrado.fernet_cifrador import FernetCifradorClaves
from src.infrastructure.http.flask_app import create_app
from src.infrastructure.persistence.in_memory.in_memory_repository import InMemoryEmpresasRepository
from tests.helpers.emision_fixtures import FakeFileStorage
from tests.unit.application.test_empresas_subir_firma import AHORA, CLAVE, hacer_p12

RUC = "1790011674001"


@pytest.fixture
def mundo(monkeypatch):
    repo, storage, logger = InMemoryEmpresasRepository(), FakeFileStorage(), NullActivityLogger()
    UpsertEmpresaUseCase(repository=repo).execute(UpsertEmpresaInput(
        id=None, ruc=RUC, razon_social="Empresa Uno SA", direccion_matriz="Quito",
        firma_elec="/certs/uno.p12", logo="no-logo.png",
    )).unwrap()
    contenedor = SimpleNamespace(
        subir_firma_empresa_use_case=SubirFirmaEmpresaUseCase(
            repository=repo, file_storage=storage, logger=logger, reloj=lambda: AHORA,
            cifrador=FernetCifradorClaves([Fernet.generate_key().decode()]),
        ),
        eliminar_clave_firma_use_case=EliminarClaveFirmaUseCase(repository=repo, logger=logger),
        get_empresa_use_case=GetEmpresaUseCase(repository=repo),
    )
    monkeypatch.setattr(empresas_routes, "_container_override", contenedor)
    return SimpleNamespace(client=create_app().test_client(), repo=repo)


def _subir(mundo, **extra):
    cuerpo = {"contenido": base64.b64encode(hacer_p12()).decode(), "clave": CLAVE, **extra}
    return mundo.client.put(f"/api/empresas/{RUC}/firma", json=cuerpo)


@pytest.mark.e2e
def test_subir_con_guardar_clave(mundo) -> None:
    r = _subir(mundo, guardar_clave=True)

    assert r.status_code == 200 and r.get_json()["data"]["firma_clave_guardada"] is True
    texto = r.get_data(as_text=True)
    assert CLAVE not in texto and "firma_clave_cifrada" not in texto
    assert mundo.repo.obtener(ruc=RUC).firma_clave_cifrada not in texto


@pytest.mark.e2e
def test_subir_sin_guardar_clave(mundo) -> None:
    r = _subir(mundo)
    assert r.status_code == 200 and r.get_json()["data"]["firma_clave_guardada"] is False


@pytest.mark.e2e
def test_guardar_clave_null_o_texto_400(mundo) -> None:
    for valor in (None, "true"):
        r = _subir(mundo, guardar_clave=valor)
        assert r.status_code == 400
        assert r.get_json()["error"]["message"] == "guardar_clave debe ser true o false."


@pytest.mark.e2e
def test_get_muestra_la_bandera_y_no_la_clave(mundo) -> None:
    _subir(mundo, guardar_clave=True)

    r = mundo.client.get(f"/api/empresas/{RUC}?key=ruc")

    data = r.get_json()["data"]
    assert data["firma_clave_guardada"] is True and "firma_clave_cifrada" not in data


@pytest.mark.e2e
def test_eliminar_clave(mundo) -> None:
    _subir(mundo, guardar_clave=True)

    r = mundo.client.delete(f"/api/empresas/{RUC}/firma/clave")

    assert r.status_code == 200 and r.get_json()["data"]["firma_clave_guardada"] is False
    assert mundo.repo.obtener(ruc=RUC).firma_clave_cifrada is None


@pytest.mark.e2e
def test_eliminar_clave_empresa_inexistente_404(mundo) -> None:
    assert mundo.client.delete("/api/empresas/0990000001001/firma/clave").status_code == 404
