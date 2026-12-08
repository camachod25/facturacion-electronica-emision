"""PUT /api/empresas/<ruc>/logo y /firma: validan el archivo, lo guardan en el storage y actualizan la empresa."""
from __future__ import annotations

import base64
from types import SimpleNamespace

import pytest

import src.infrastructure.http.routes.empresas_routes as empresas_routes
from src.application.empresas.dtos.upsert_empresas_dto import UpsertEmpresaInput
from src.application.empresas.use_cases.subir_firma import SubirFirmaEmpresaUseCase
from src.application.empresas.use_cases.subir_logo import SubirLogoEmpresaUseCase
from src.application.empresas.use_cases.upsert_empresa import UpsertEmpresaUseCase
from src.application.logs.ports.activity_logger import NullActivityLogger
from src.infrastructure.http.flask_app import create_app
from src.infrastructure.persistence.in_memory.in_memory_repository import InMemoryEmpresasRepository
from tests.helpers.emision_fixtures import FakeFileStorage
from tests.unit.application.test_empresas_subir_firma import AHORA, CLAVE, hacer_p12

RUC = "1790011674001"
PNG = b"\x89PNG\r\n\x1a\n" + b"datos"


@pytest.fixture
def mundo(monkeypatch):
    repo, storage, logger = InMemoryEmpresasRepository(), FakeFileStorage(), NullActivityLogger()
    UpsertEmpresaUseCase(repository=repo).execute(UpsertEmpresaInput(
        id=None, ruc=RUC, razon_social="Empresa Uno SA", direccion_matriz="Quito",
        firma_elec="/certs/uno.p12", logo="no-logo.png",
    )).unwrap()
    contenedor = SimpleNamespace(
        subir_logo_empresa_use_case=SubirLogoEmpresaUseCase(repository=repo, file_storage=storage, logger=logger),
        subir_firma_empresa_use_case=SubirFirmaEmpresaUseCase(
            repository=repo, file_storage=storage, logger=logger, reloj=lambda: AHORA
        ),
    )
    monkeypatch.setattr(empresas_routes, "_container_override", contenedor)
    return SimpleNamespace(client=create_app().test_client(), repo=repo, storage=storage)


def _b64(datos: bytes) -> str:
    return base64.b64encode(datos).decode()


@pytest.mark.e2e
def test_subir_logo(mundo) -> None:
    r = mundo.client.put(f"/api/empresas/{RUC}/logo", json={"contenido": _b64(PNG)})

    assert r.status_code == 200 and r.get_json()["data"]["logo"] == f"/logos/{RUC}/{RUC}.png"
    assert f"/logos/{RUC}/{RUC}.png" in mundo.storage.files


@pytest.mark.e2e
def test_subir_firma_guarda_el_vencimiento_y_no_devuelve_la_clave(mundo) -> None:
    r = mundo.client.put(f"/api/empresas/{RUC}/firma", json={"contenido": _b64(hacer_p12()), "clave": CLAVE})

    assert r.status_code == 200
    data = r.get_json()["data"]
    assert data["firma_elec"] == f"/firmas/{RUC}/{RUC}.p12" and data["firma_vence"]
    assert CLAVE not in r.get_data(as_text=True)


@pytest.mark.e2e
def test_errores(mundo) -> None:
    assert mundo.client.put("/api/empresas/0990000001001/logo", json={"contenido": _b64(PNG)}).status_code == 404
    assert mundo.client.put(f"/api/empresas/{RUC}/logo", json={"contenido": "###"}).status_code == 400
    mala = mundo.client.put(f"/api/empresas/{RUC}/firma", json={"contenido": _b64(hacer_p12()), "clave": "otra"})
    assert mala.status_code == 400 and mala.get_json()["error"]["message"] == "La clave no abre el archivo de firma"
    assert mundo.client.put(f"/api/empresas/{RUC}/firma", data="no json").status_code == 400
