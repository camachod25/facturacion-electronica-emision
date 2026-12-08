"""Contexto de ejecucion (request HTTP o tarea Celery) que se agrega solo a cada log."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Iterator

_referencia: ContextVar[str | None] = ContextVar("log_referencia", default=None)
_id_empresa: ContextVar[int | None] = ContextVar("log_id_empresa", default=None)


def referencia_actual() -> str | None:
    return _referencia.get()


def id_empresa_actual() -> int | None:
    return _id_empresa.get()


def set_referencia(valor: str | None) -> None:
    _referencia.set(valor)


def set_id_empresa(valor: int | None) -> None:
    _id_empresa.set(valor)


@contextmanager
def contexto_log(referencia: str | None = None) -> Iterator[None]:
    """Fija la referencia (id de request o de tarea) mientras dura el bloque."""
    tokens = (_referencia.set(referencia), _id_empresa.set(None))
    try:
        yield
    finally:
        _referencia.reset(tokens[0])
        _id_empresa.reset(tokens[1])
