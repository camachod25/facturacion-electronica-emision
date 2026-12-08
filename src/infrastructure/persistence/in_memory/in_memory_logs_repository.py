from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime

from src.application.logs.ports.logs_repository import LogFiltros, LogsRepository
from src.domain.logs.entities.log_entry import NIVELES, ORDEN_NIVEL, LogEntry


@dataclass
class InMemoryLogsRepository(LogsRepository):
    _data: list[LogEntry] = field(default_factory=list)
    _seq: int = 1

    def guardar(self, entry: LogEntry) -> LogEntry:
        guardado = replace(entry, id=self._seq)
        self._seq += 1
        self._data.append(guardado)
        return guardado

    @staticmethod
    def _cumple(e: LogEntry, f: LogFiltros) -> bool:
        return (
            (f.id is None or e.id == f.id)
            and (f.tipo is None or e.tipo == f.tipo)
            and (f.nivel_minimo is None or ORDEN_NIVEL[e.tipo] >= ORDEN_NIVEL[f.nivel_minimo])
            and (f.desde is None or e.fecha >= f.desde)
            and (f.hasta is None or e.fecha < f.hasta)
            and (f.modulo is None or e.modulo == f.modulo)
            and (f.evento is None or (e.evento or "").startswith(f.evento))
            and (f.clave_acceso is None or e.clave_acceso == f.clave_acceso)
            and (f.id_empresa is None or e.id_empresa == f.id_empresa)
            and (f.referencia is None or e.referencia == f.referencia)
            and (f.texto is None or f.texto.lower() in e.mensaje.lower())
        )

    def listar(self, filtros: LogFiltros, page: int = 1, limit: int = 50, ascendente: bool = False) -> list[LogEntry]:
        filas = sorted(
            (e for e in self._data if self._cumple(e, filtros)), key=lambda e: (e.fecha, e.id), reverse=not ascendente
        )
        limit = max(1, int(limit))
        inicio = (max(1, int(page)) - 1) * limit
        return filas[inicio:inicio + limit]

    def contar(self, filtros: LogFiltros) -> int:
        return sum(1 for e in self._data if self._cumple(e, filtros))

    def purgar(self, antes_de: datetime, nivel_maximo: str | None = None) -> int:
        limite = ORDEN_NIVEL[nivel_maximo] if nivel_maximo else len(NIVELES)
        antes = len(self._data)
        self._data = [e for e in self._data if not (e.fecha < antes_de and ORDEN_NIVEL[e.tipo] <= limite)]
        return antes - len(self._data)
