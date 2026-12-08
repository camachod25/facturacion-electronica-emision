from __future__ import annotations

from types import SimpleNamespace

import pytest

import src.infrastructure.http.routes.empresas_routes as empresas_routes
import src.infrastructure.http.routes.establecimientos_routes as establecimientos_routes
import src.infrastructure.http.routes.puntos_emision_routes as puntos_emision_routes
from src.application.empresas.use_cases.delete_empresas import DeleteEmpresasUseCase
from src.application.empresas.use_cases.get_empresa import GetEmpresaUseCase
from src.application.empresas.use_cases.list_empresas import ListEmpresasUseCase
from src.application.empresas.use_cases.upsert_empresa import UpsertEmpresaUseCase
from src.application.establecimientos.use_cases.delete_establecimientos import (
    DeleteEstablecimientosUseCase,
)
from src.application.establecimientos.use_cases.get_establecimiento import (
    GetEstablecimientoUseCase,
)
from src.application.establecimientos.use_cases.list_establecimientos import (
    ListEstablecimientosUseCase,
)
from src.application.establecimientos.use_cases.upsert_establecimiento import (
    UpsertEstablecimientoUseCase,
)
from src.application.puntos_emision.use_cases.delete_puntos_emision import (
    DeletePuntosEmisionUseCase,
)
from src.application.puntos_emision.use_cases.get_punto_emision import (
    GetPuntoEmisionUseCase,
)
from src.application.puntos_emision.use_cases.list_puntos_emision import (
    ListPuntosEmisionUseCase,
)
from src.application.puntos_emision.use_cases.upsert_punto_emision import (
    UpsertPuntoEmisionUseCase,
)
from src.infrastructure.http.flask_app import create_app
from src.infrastructure.persistence.in_memory.in_memory_emision_repository import InMemoryConsultaDocumentosEmitidos
from src.infrastructure.persistence.in_memory.in_memory_repository import (
    InMemoryEmpresasRepository,
    InMemoryEstablecimientosRepository,
    InMemoryPuntosEmisionRepository,
)


@pytest.mark.e2e
def test_e2e_configuracion_empresa_estab_punto_via_http(monkeypatch: pytest.MonkeyPatch) -> None:
    empresas_repo = InMemoryEmpresasRepository()
    estabs_repo = InMemoryEstablecimientosRepository()
    ptos_repo = InMemoryPuntosEmisionRepository()

    fake_container = SimpleNamespace(
        upsert_empresa_use_case=UpsertEmpresaUseCase(repository=empresas_repo),
        list_empresas_use_case=ListEmpresasUseCase(repository=empresas_repo),
        get_empresa_use_case=GetEmpresaUseCase(repository=empresas_repo),
        delete_empresas_use_case=DeleteEmpresasUseCase(repository=empresas_repo),
        upsert_establecimiento_use_case=UpsertEstablecimientoUseCase(repository=estabs_repo, puntos=ptos_repo, documentos=InMemoryConsultaDocumentosEmitidos()),
        list_establecimientos_use_case=ListEstablecimientosUseCase(repository=estabs_repo),
        get_establecimiento_use_case=GetEstablecimientoUseCase(repository=estabs_repo),
        delete_establecimientos_use_case=DeleteEstablecimientosUseCase(repository=estabs_repo, puntos=ptos_repo, documentos=InMemoryConsultaDocumentosEmitidos()),
        upsert_punto_emision_use_case=UpsertPuntoEmisionUseCase(repository=ptos_repo, establecimientos=estabs_repo, documentos=InMemoryConsultaDocumentosEmitidos()),
        list_puntos_emision_use_case=ListPuntosEmisionUseCase(repository=ptos_repo),
        get_punto_emision_use_case=GetPuntoEmisionUseCase(repository=ptos_repo),
        delete_puntos_emision_use_case=DeletePuntosEmisionUseCase(repository=ptos_repo, establecimientos=estabs_repo, documentos=InMemoryConsultaDocumentosEmitidos()),
    )
    monkeypatch.setattr(empresas_routes, "_container_override", fake_container)
    monkeypatch.setattr(establecimientos_routes, "_container_override", fake_container)
    monkeypatch.setattr(puntos_emision_routes, "_container_override", fake_container)

    app = create_app()
    client = app.test_client()

    empresa_resp = client.post(
        "/api/empresas",
        json={
            "id": None,
            "ruc": "1790011674001",
            "razon_social": "Empresa Uno SA",
            "direccion_matriz": "Quito",
            "firma_elec": "/certs/uno.p12",
            "logo": "/logos/uno.png",
            "telefono": "022222222",
            "correo": "empresa1@example.com",
            "nombre_comercial": "Empresa Uno",
            "contribuyente_especial": "123",
            "obligado_contabilidad": "SI",
            "contribuyente_rimpe": "RIMPE",
            "agente_retencion": 1,
            "gran_contribuyente": "NO",
        },
    )
    assert empresa_resp.status_code == 200
    empresa_data = empresa_resp.get_json()["data"]

    empresa_get = client.get(f"/api/empresas/{empresa_data['ruc']}")
    assert empresa_get.status_code == 200
    assert empresa_get.get_json()["data"]["razon_social"] == "Empresa Uno SA"

    estab_resp = client.post(
        "/api/establecimientos",
        json={
            "id": None,
            "id_empresa": empresa_data["id"],
            "establecimiento": "001",
            "alias": "Matriz",
            "direccion": "Centro",
        },
    )
    assert estab_resp.status_code == 200
    estab_data = estab_resp.get_json()["data"]
    assert estab_data["establecimiento"] == "001"

    estab_get = client.get(
        "/api/establecimientos/buscar",
        query_string={"id_empresa": empresa_data["id"], "establecimiento": "001"},
    )
    assert estab_get.status_code == 200
    assert estab_get.get_json()["data"]["alias"] == "Matriz"

    punto_resp = client.post(
        "/api/puntos-emision",
        json={
            "id": None,
            "id_establecimiento": estab_data["id"],
            "punto_emision": "001",
            "factura": 1,
            "nota_deb": 2,
            "nota_cred": 3,
            "comp_ret": 4,
            "liq_com": 5,
            "guia_rem": 6,
            "activo": True,
            "ambiente": 1,
            "info_adicional": "Caja principal",
        },
    )
    assert punto_resp.status_code == 200
    punto_data = punto_resp.get_json()["data"]
    assert punto_data["punto_emision"] == "001"

    punto_list = client.get("/api/puntos-emision/listar", query_string={"activo": "true"})
    assert punto_list.status_code == 200
    assert punto_list.get_json()["data"]["total"] == 1

    punto_get = client.get(
        "/api/puntos-emision/buscar",
        query_string={"id_establecimiento": estab_data["id"], "punto_emision": "001"},
    )
    assert punto_get.status_code == 200
    assert punto_get.get_json()["data"]["info_adicional"] == "Caja principal"

    delete_punto = client.delete(
        "/api/puntos-emision/eliminar",
        query_string={"id_establecimiento": estab_data["id"], "punto_emision": "001"},
    )
    # Es el unico punto activo de la empresa: ni el punto ni su establecimiento se pueden eliminar.
    assert delete_punto.status_code == 400
    assert "último punto de emisión activo" in delete_punto.get_json()["error"]["message"]

    delete_estab = client.delete(
        "/api/establecimientos/eliminar",
        query_string={"id_empresa": empresa_data["id"], "establecimiento": "001"},
    )
    assert delete_estab.status_code == 400
    assert "último punto de emisión activo" in delete_estab.get_json()["error"]["message"]

    delete_empresa = client.delete(f"/api/empresas/{empresa_data['ruc']}")
    assert delete_empresa.status_code == 200
    assert delete_empresa.get_json()["data"]["deleted"] is True

