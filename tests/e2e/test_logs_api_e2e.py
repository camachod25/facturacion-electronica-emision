from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.application.logs.use_cases.list_logs import DocumentoTimelineUseCase, ListLogsUseCase
from src.infrastructure.adapters.logging.db_activity_logger import DbActivityLogger
from src.infrastructure.http.flask_app import create_app
from src.infrastructure.http.routes import logs_routes
from src.infrastructure.persistence.in_memory.in_memory_logs_repository import InMemoryLogsRepository


@pytest.fixture
def client(monkeypatch):
    repo = InMemoryLogsRepository()
    container = SimpleNamespace(
        logs_repository=repo,
        activity_logger=DbActivityLogger(repo, nivel_minimo="debug"),
        list_logs_use_case=ListLogsUseCase(repository=repo),
        documento_timeline_use_case=DocumentoTimelineUseCase(repository=repo),
    )
    monkeypatch.setattr(logs_routes, "_container_override", container)
    app = create_app(container_getter=lambda: container)
    return app.test_client(), container


@pytest.mark.e2e
def test_consultar_logs_y_timeline_por_documento(client) -> None:
    http, c = client
    clave = "3" * 49
    c.activity_logger.info("factura.xml.generado", "xml ok", clave_acceso=clave, id_empresa=5)
    c.activity_logger.error("factura.sri.envio_error", "sri caido", clave_acceso=clave, id_empresa=5)
    c.activity_logger.info("anexo.descarga.ok", "otro")

    data = http.get("/api/logs?tipo=error").get_json()["data"]
    assert data["total"] == 1 and data["items"][0]["evento"] == "factura.sri.envio_error"

    por_evento = http.get("/api/logs?evento=factura.&orden=asc").get_json()["data"]
    assert [i["mensaje"] for i in por_evento["items"]] == ["xml ok", "sri caido"]

    timeline = http.get(f"/api/logs/documento/{clave}").get_json()["data"]
    assert timeline["clave_acceso"] == clave and len(timeline["eventos"]) == 2

    assert http.get("/api/logs?tipo=inventado").status_code == 400
    assert http.get("/api/logs?desde=ayer").status_code == 400


@pytest.mark.e2e
def test_cada_request_recibe_referencia_y_los_errores_http_se_registran(client) -> None:
    http, c = client
    r = http.get("/api/logs/documento/xx", headers={"X-Request-ID": "mi-ref-1"})
    assert r.headers["X-Request-ID"] == "mi-ref-1"
    assert http.get("/api/logs").headers["X-Request-ID"]  # se genera si no viene

    http.get("/api/logs?tipo=inventado", headers={"X-Request-ID": "ref-mala"})  # 400
    [fallo] = c.logs_repository.listar(__import__("src.application.logs.ports.logs_repository", fromlist=["LogFiltros"]).LogFiltros(referencia="ref-mala"))
    assert (fallo.tipo, fallo.evento, fallo.contexto["status"]) == ("warning", "http.request", 400)
    assert fallo.contexto["ruta"] == "/api/logs"


@pytest.mark.e2e
def test_purgar_logs(client) -> None:
    http, c = client
    c.activity_logger.info("a.b", "viejo")
    assert http.post("/api/logs/purgar", json={"dias": 0}).status_code == 400
    assert http.post("/api/logs/purgar", json={"dias": 1}).get_json()["data"]["eliminados"] == 0
