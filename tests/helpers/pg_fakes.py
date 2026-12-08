"""Conexion y cursor falsos para probar los repositorios Pg sin base de datos.

Cada `execute` consume el siguiente `CursorState` y guarda el SQL y los parametros en `sentencias`.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CursorState:
    rows: list[tuple]
    description: list[tuple]
    rowcount: int = 1


class FakeCursor:
    def __init__(self, states: list[CursorState], sentencias: list[tuple[str, object]]) -> None:
        self._states = states
        self.sentencias = sentencias
        self.description: list[tuple] = []
        self.rowcount = 0
        self._current_rows: list[tuple] = []

    def execute(self, sql: str, params: object = None) -> None:
        self.sentencias.append((sql, params))
        state = self._states.pop(0)
        if isinstance(state, Exception):
            raise state
        self.description = state.description
        self.rowcount = state.rowcount
        self._current_rows = list(state.rows)

    def fetchone(self):
        return self._current_rows.pop(0) if self._current_rows else None

    def fetchall(self):
        rows = list(self._current_rows)
        self._current_rows.clear()
        return rows

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


@dataclass
class FakeConnection:
    states: list = field(default_factory=list)
    sentencias: list = field(default_factory=list)

    def cursor(self) -> FakeCursor:
        return FakeCursor(self.states, self.sentencias)

    def commit(self) -> None:
        return None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False
