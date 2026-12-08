from __future__ import annotations

from types import SimpleNamespace

import pytest
from flask import Flask

import src.infrastructure.http.routes.catalogos_routes as catalogos_routes
from src.application.catalogos.use_cases.create_catalogos import CreateCatalogosUseCase
from src.application.catalogos.use_cases.delete_catalogos import DeleteCatalogosUseCase
from src.application.catalogos.use_cases.get_catalogos import GetCatalogosUseCase
from src.application.catalogos.use_cases.list_catalogos import ListCatalogosUseCase
from tests.helpers.in_memory_catalogos_repo import InMemoryCatalogosStubRepository


@pytest.mark.e2e
def test_e2e_catalogos_crud_via_http(monkeypatch: pytest.MonkeyPatch) -> None:
    repo = InMemoryCatalogosStubRepository()

    fake_container = SimpleNamespace(
        create_catalogos_use_case=CreateCatalogosUseCase(repository=repo),
        get_catalogos_use_case=GetCatalogosUseCase(repository=repo),
        list_catalogos_use_case=ListCatalogosUseCase(repository=repo),
        delete_catalogos_use_case=DeleteCatalogosUseCase(repository=repo),
    )
    monkeypatch.setattr(catalogos_routes, "_container_override", fake_container)

    app = Flask(__name__)
    app.register_blueprint(catalogos_routes.catalogos_bp, url_prefix="/api/catalogos")
    client = app.test_client()

    create_response = client.post(
        "/api/catalogos/cat_ambientes",
        json={"codigo": 2, "nombre": "PRODUCCION"},
    )
    assert create_response.status_code == 200
    assert create_response.get_json()["status"] == "success"

    get_response = client.get("/api/catalogos/cat_ambientes/2")
    assert get_response.status_code == 200
    get_data = get_response.get_json()
    assert get_data["data"]["codigo"] == 2
    assert get_data["data"]["nombre"] == "PRODUCCION"

    list_response = client.get("/api/catalogos/cat_ambientes", query_string={"page": 1, "codigo": 2})
    assert list_response.status_code == 200
    list_data = list_response.get_json()
    assert list_data["data"]["total"] == 1
    assert len(list_data["data"]["items"]) == 1

    delete_response = client.delete("/api/catalogos/cat_ambientes/2")
    assert delete_response.status_code == 200
    assert delete_response.get_json()["data"]["deleted"] is True

    list_after_delete = client.get("/api/catalogos/cat_ambientes", query_string={"page": 1})
    assert list_after_delete.status_code == 200
    assert list_after_delete.get_json()["data"]["total"] == 0
