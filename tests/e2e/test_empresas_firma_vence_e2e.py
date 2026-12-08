from __future__ import annotations

from types import SimpleNamespace

import pytest

import src.infrastructure.http.routes.empresas_routes as empresas_routes
from src.application.empresas.use_cases.upsert_empresa import UpsertEmpresaUseCase
from src.infrastructure.http.flask_app import create_app
from src.infrastructure.persistence.in_memory.in_memory_repository import InMemoryEmpresasRepository

CUERPO = {
    "id": None, "ruc": "1790011674001", "razon_social": "Empresa Uno SA",
    "direccion_matriz": "Quito", "firma_elec": "/certs/uno.p12", "logo": "/logos/uno.png",
}


@pytest.fixture
def mundo(monkeypatch):
    repo = InMemoryEmpresasRepository()
    monkeypatch.setattr(
        empresas_routes, "_container_override", SimpleNamespace(upsert_empresa_use_case=UpsertEmpresaUseCase(repository=repo))
    )
    return SimpleNamespace(client=create_app().test_client(), repo=repo)


@pytest.mark.e2e
class TestFirmaVenceNoSeAceptaEnElUpsert:
    def test_crear_con_firma_vence_se_rechaza_como_clave_desconocida(self, mundo) -> None:
        r = mundo.client.post("/api/empresas", json={**CUERPO, "firma_vence": "2030-01-01"})

        assert r.status_code == 400 and r.get_json()["status"] == "error"
        assert mundo.repo.obtener(ruc=CUERPO["ruc"]) is None

    def test_actualizar_con_firma_vence_se_rechaza_y_no_la_guarda(self, mundo) -> None:
        creada = mundo.client.post("/api/empresas", json=CUERPO).get_json()["data"]

        r = mundo.client.post("/api/empresas", json={**CUERPO, "id": creada["id"], "firma_vence": "2030-01-01"})

        assert r.status_code == 400
        assert mundo.repo.obtener(ruc=CUERPO["ruc"]).firma_vence is None
