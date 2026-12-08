from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from src.application.logs.ports.logs_repository import LogFiltros
from src.application.logs.use_cases.purge_logs import PurgeLogsInput, PurgeLogsUseCase
from src.domain.logs.entities.log_entry import LogEntry
from src.infrastructure.adapters.logging.db_activity_logger import DbActivityLogger
from src.infrastructure.persistence.in_memory.in_memory_logs_repository import InMemoryLogsRepository

AHORA = datetime(2025, 6, 30, 12, 0, 0)


def _log(repo, nivel: str, dias_atras: int, evento: str = "x.y") -> None:
    repo.guardar(LogEntry(tipo=nivel, mensaje=f"{nivel}-{dias_atras}", modulo="x", fecha=AHORA - timedelta(days=dias_atras), evento=evento))


@pytest.fixture
def repo() -> InMemoryLogsRepository:
    r = InMemoryLogsRepository()
    for nivel in ("debug", "info", "warning", "error", "critical"):
        _log(r, nivel, 10)    # recientes: nunca se borran
        _log(r, nivel, 60)    # pasaron el plazo corto
        _log(r, nivel, 200)   # pasaron tambien el plazo largo
    return r


def _quedan(repo) -> set[str]:
    return {e.mensaje for e in repo.listar(LogFiltros(), limit=1000)}


@pytest.mark.unit
def test_politica_por_nivel(repo) -> None:
    out = PurgeLogsUseCase(repository=repo).execute(PurgeLogsInput(dias_corto=30, dias_largo=180), ahora=AHORA).unwrap()
    quedan = _quedan(repo)
    # info y debug: solo los de 10 dias; warning/error/critical: los de 10 y 60 dias
    assert {m for m in quedan if m.startswith(("debug", "info"))} == {"debug-10", "info-10"}
    assert {m for m in quedan if m.startswith(("warning", "error", "critical"))} == {
        f"{n}-{d}" for n in ("warning", "error", "critical") for d in (10, 60)
    }
    assert (out.eliminados_corto, out.eliminados_largo, out.total) == (4, 3, 7)


@pytest.mark.unit
def test_es_idempotente(repo) -> None:
    uc = PurgeLogsUseCase(repository=repo)
    uc.execute(PurgeLogsInput(), ahora=AHORA)
    segunda = uc.execute(PurgeLogsInput(), ahora=AHORA).unwrap()
    assert segunda.total == 0


@pytest.mark.unit
def test_deja_constancia_de_la_purga_en_el_log(repo) -> None:
    uc = PurgeLogsUseCase(repository=repo, logger=DbActivityLogger(repo, nivel_minimo="info"))
    uc.execute(PurgeLogsInput(dias_corto=30, dias_largo=180), ahora=datetime.now())
    [e] = repo.listar(LogFiltros(evento="logs.purga"))
    assert e.contexto["dias_corto"] == 30 and e.contexto["dias_largo"] == 180 and "eliminado" in e.mensaje


@pytest.mark.unit
@pytest.mark.parametrize(
    "kw",
    [{"dias_corto": 0}, {"dias_largo": 0}, {"dias_corto": 90, "dias_largo": 30}, {"nivel_corto": "otro"}, {"dias_corto": "30"}],
)
def test_politica_invalida(kw) -> None:
    with pytest.raises(Exception):
        PurgeLogsInput(**kw)


@pytest.mark.unit
def test_la_tarea_programada_usa_la_configuracion_y_esta_en_el_beat(repo, monkeypatch) -> None:
    from types import SimpleNamespace

    from src.infrastructure.tasks import purgar_logs_task as modulo
    from src.infrastructure.tasks.celery_app import celery_app

    monkeypatch.setattr(modulo, "container", SimpleNamespace(purge_logs_use_case=PurgeLogsUseCase(repository=repo)))
    monkeypatch.setattr(modulo, "get_config", lambda: SimpleNamespace(log_retention_days=1, log_retention_days_errors=2))
    resultado = modulo.purgar_logs_task.run()
    assert resultado["eliminados_corto"] + resultado["eliminados_largo"] > 0

    programada = celery_app.conf.beat_schedule["purgar-logs-diario"]
    assert programada["task"] == "logs.purgar" and programada["schedule"].hour == {3}
    assert celery_app.conf.task_routes["logs.purgar"] == {"queue": "default"}
