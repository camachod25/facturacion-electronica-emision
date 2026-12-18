from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.application.logs.ports.activity_logger import NullActivityLogger
from src.infrastructure.http.flask_app import create_app
from src.infrastructure.http.routes import emitidos_routes
from tests.helpers.emision_fixtures import RUC_EMPRESA, Emision, factura_payload


@pytest.fixture
def client(monkeypatch):
    em = Emision()
    container = SimpleNamespace(activity_logger=NullActivityLogger(), emision={"facturas": em.services})
    monkeypatch.setattr(emitidos_routes, "_container_override", container)
    return create_app().test_client(), em


BASE = "/api/emitidos/facturas"


@pytest.mark.e2e
def test_flujo_por_pasos_via_http(client) -> None:
    http, em = client
    body = {"ruc": RUC_EMPRESA}

    r = http.post(f"{BASE}/recibir", json={**body, "facturas": [factura_payload(estado_consolidacion="P")]})
    assert r.status_code == 200 and r.get_json()["data"]["processed"] == 1

    assert http.post(f"{BASE}/crear-xml", json={**body, "clave_firma": "x"}).get_json()["data"]["processed"] == 1
    assert http.post(f"{BASE}/enviar-sri", json=body).get_json()["data"]["processed"] == 1
    assert http.post(f"{BASE}/validar-sri", json=body).get_json()["data"]["processed"] == 1

    emitidas = http.post(f"{BASE}/consultar-emitidas", json=body).get_json()["data"]["facturas"]
    assert emitidas[0]["estado_sri"] == "AUTORIZADO"
    clave = emitidas[0]["clave_acceso"]

    listado = http.get(f"{BASE}/listar?estado=AUTORIZADO").get_json()["data"]
    assert listado["total"] == 1 and listado["items"][0]["num_factura"] == "001-002-000000015"

    assert http.post(f"{BASE}/consolidar", json={**body, "clave_acceso": clave}).status_code == 200
    assert http.post(f"{BASE}/consultar-emitidas", json=body).get_json()["data"]["facturas"] == []
    assert http.post(f"{BASE}/anular", json={**body, "clave_acceso": clave}).status_code == 200
    assert http.get(f"{BASE}/listar?estado=ANULADO").get_json()["data"]["total"] == 1


@pytest.mark.e2e
def test_errores_http(client) -> None:
    http, _ = client
    assert http.post(f"{BASE}/enviar-sri", json={}).status_code == 400  # falta ruc
    no_existe = http.post(f"{BASE}/consolidar", json={"ruc": RUC_EMPRESA, "clave_acceso": "1" * 49})
    assert no_existe.status_code == 404 and no_existe.get_json()["error"]["code"] == "ENTITY_NOT_FOUND"
    assert http.post(f"{BASE}/emitir", json={"ruc": RUC_EMPRESA}).status_code == 400  # faltan las facturas
    assert http.get(f"{BASE}/listar?fecha_desde=02/01/2025").status_code == 400


# --- clave_firma opcional cuando la empresa tiene la clave guardada ---

from cryptography.fernet import Fernet  # noqa: E402

from src.infrastructure.adapters.cifrado.fernet_cifrador import FernetCifradorClaves  # noqa: E402


def _guardar_clave(em) -> None:
    cifrador = FernetCifradorClaves([Fernet.generate_key().decode()])
    em.services.create_xml.cifrador = cifrador
    em.empresas.guardar_clave_firma(em.id_empresa, cifrador.cifrar("clave-guardada"))


@pytest.fixture
def encolados(monkeypatch):
    lista: list = []
    monkeypatch.setattr(emitidos_routes.emitir_documentos_task, "delay", lambda *a: lista.append(a) or SimpleNamespace(id="t-1"))
    return lista


@pytest.mark.e2e
def test_emitir_sin_clave_y_sin_clave_guardada_400(client, encolados) -> None:
    http, _ = client
    r = http.post(f"{BASE}/emitir", json={"ruc": RUC_EMPRESA, "facturas": [factura_payload()]})
    assert r.status_code == 400 and r.get_json()["error"]["message"] == "Se necesita la contraseña de la firma."
    assert encolados == []


@pytest.mark.e2e
def test_emitir_sin_clave_con_clave_guardada_no_la_encola(client, encolados) -> None:
    http, em = client
    _guardar_clave(em)

    r = http.post(f"{BASE}/emitir", json={"ruc": RUC_EMPRESA, "clave_firma": "  ", "facturas": [factura_payload()]})

    assert r.status_code == 202
    ((tipo, payload),) = encolados
    assert tipo == "facturas" and "clave_firma" not in payload
    assert "clave-guardada" not in repr(payload)


@pytest.mark.e2e
def test_emitir_con_clave_la_encola(client, encolados) -> None:
    http, _ = client
    r = http.post(f"{BASE}/emitir", json={"ruc": RUC_EMPRESA, "clave_firma": "x", "facturas": [factura_payload()]})
    assert r.status_code == 202 and encolados[0][1]["clave_firma"] == "x"


@pytest.mark.e2e
def test_crear_xml_sin_clave_usa_la_guardada(client) -> None:
    http, em = client
    _guardar_clave(em)
    http.post(f"{BASE}/recibir", json={"ruc": RUC_EMPRESA, "facturas": [factura_payload()]})

    r = http.post(f"{BASE}/crear-xml", json={"ruc": RUC_EMPRESA})

    assert r.status_code == 200 and r.get_json()["data"]["processed"] == 1
    assert [c[2] for c in em.signer.calls] == ["clave-guardada"]


@pytest.mark.e2e
def test_emitir_con_clave_guardada_pero_sin_llave_400_sin_encolar(client, encolados) -> None:
    from src.application.empresas.ports.cifrador_claves import CifradorDeshabilitado

    http, em = client
    _guardar_clave(em)
    em.services.create_xml.cifrador = CifradorDeshabilitado()

    r = http.post(f"{BASE}/emitir", json={"ruc": RUC_EMPRESA, "facturas": [factura_payload()]})

    assert r.status_code == 400 and "FIRMA_CLAVE_KEY" in r.get_json()["error"]["message"]
    assert encolados == []
