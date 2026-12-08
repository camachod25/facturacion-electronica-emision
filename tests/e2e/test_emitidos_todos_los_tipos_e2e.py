"""Las rutas /api/emitidos/<tipo>/* se generan para cada comprobante: se prueban todas con el mismo guion."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.application.emision.specs import ESPECIFICACIONES
from src.application.logs.ports.activity_logger import NullActivityLogger
from src.infrastructure.http.flask_app import create_app
from src.infrastructure.http.routes import emitidos_routes
from tests.helpers.emision_fixtures import RUC_EMPRESA, Emision
from tests.helpers.emision_tipos import TIPOS, TipoCaso

tipos = pytest.mark.parametrize("caso", TIPOS, ids=[t.nombre for t in TIPOS])


@pytest.fixture
def app_con_todos(monkeypatch):
    ems = {}
    for caso in TIPOS:
        em = Emision(spec=caso.spec, repo_cls=caso.repo)
        ems[caso.spec.clave_payload] = em
    container = SimpleNamespace(
        activity_logger=NullActivityLogger(), emision={k: e.services for k, e in ems.items()}
    )
    monkeypatch.setattr(emitidos_routes, "_container_override", container)
    return create_app().test_client(), ems


@pytest.mark.e2e
def test_todos_los_tipos_registrados_tienen_sus_rutas_y_la_misma_forma() -> None:
    app = create_app()
    reglas = {r.rule for r in app.url_map.iter_rules()}
    acciones = {
        "recibir", "crear-xml", "enviar-sri", "validar-sri", "emitir", "emitir/estado/<task_id>",
        "consultar-emitidas", "consolidar", "anular", "enviar-email", "xml", "ride", "listar", "exportar",
    }
    assert set(ESPECIFICACIONES) == {t.spec.clave_payload for t in TIPOS}, "falta un caso de prueba para un tipo"
    for spec in ESPECIFICACIONES.values():
        for accion in acciones:
            assert f"/api/emitidos/{spec.ruta_url}/{accion}" in reglas, (spec.ruta_url, accion)


@tipos
@pytest.mark.e2e
def test_flujo_por_pasos_via_http(app_con_todos, caso: TipoCaso) -> None:
    http, ems = app_con_todos
    spec = caso.spec
    base = f"/api/emitidos/{spec.ruta_url}"
    body = {"ruc": RUC_EMPRESA}

    r = http.post(f"{base}/recibir", json={**body, spec.clave_payload: [caso.payload(estado_consolidacion="P")]})
    assert r.status_code == 200 and r.get_json()["data"]["processed"] == 1, r.get_json()
    assert http.post(f"{base}/crear-xml", json={**body, "clave_firma": "x"}).get_json()["data"]["processed"] == 1
    assert http.post(f"{base}/enviar-sri", json=body).get_json()["data"]["processed"] == 1
    assert http.post(f"{base}/validar-sri", json=body).get_json()["data"]["processed"] == 1

    emitidas = http.post(f"{base}/consultar-emitidas", json=body).get_json()["data"]["facturas"]
    assert emitidas[0]["estado_sri"] == "AUTORIZADO"
    clave = emitidas[0]["clave_acceso"]

    listado = http.get(f"{base}/listar?estado=AUTORIZADO").get_json()["data"]
    assert listado["total"] == 1 and listado["items"][0][spec.num_key] == caso.numero
    assert spec.totales_key in listado and "numero" not in listado["items"][0]

    assert http.post(f"{base}/consolidar", json={**body, "clave_acceso": clave}).status_code == 200
    assert http.post(f"{base}/consultar-emitidas", json=body).get_json()["data"]["facturas"] == []
    assert http.post(f"{base}/anular", json={**body, "clave_acceso": clave}).status_code == 200
    assert http.get(f"{base}/listar?estado=ANULADO").get_json()["data"]["total"] == 1


@tipos
@pytest.mark.e2e
def test_errores_http_de_cada_tipo(app_con_todos, caso: TipoCaso) -> None:
    http, _ = app_con_todos
    base = f"/api/emitidos/{caso.spec.ruta_url}"
    assert http.post(f"{base}/enviar-sri", json={}).status_code == 400
    no_existe = http.post(f"{base}/consolidar", json={"ruc": RUC_EMPRESA, "clave_acceso": "1" * 49})
    assert no_existe.status_code == 404 and no_existe.get_json()["error"]["code"] == "ENTITY_NOT_FOUND"
    assert http.post(f"{base}/emitir", json={"ruc": RUC_EMPRESA}).status_code == 400
    assert http.get(f"{base}/xml").status_code == 400  # sin clave_acceso
    assert http.get(f"{base}/listar?fecha_desde=02/01/2025").status_code == 400


@pytest.mark.e2e
def test_la_guia_acepta_el_nombre_antiguo_guias_para_la_lista(app_con_todos) -> None:
    http, _ = app_con_todos
    from tests.helpers.emision_fixtures import guia_remision_payload

    r = http.post("/api/emitidos/guias-remision/recibir", json={"ruc": RUC_EMPRESA, "guias": [guia_remision_payload()]})
    assert r.get_json()["data"]["processed"] == 1


