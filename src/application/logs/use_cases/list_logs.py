from __future__ import annotations

from dataclasses import dataclass
from math import ceil

from src.application.logs.dtos.logs_dto import PAGE_SIZE, ListLogsInput, ListLogsOutput, LogItem
from src.application.logs.ports.logs_repository import LogFiltros, LogsRepository
from src.shared.result import Result


@dataclass
class ListLogsUseCase:
    repository: LogsRepository

    def execute(self, dto: ListLogsInput) -> Result[ListLogsOutput]:
        try:
            filtros = dto.to_filtros()
            filas = self.repository.listar(filtros, page=dto.page, limit=PAGE_SIZE, ascendente=dto.ascendente)
            total = self.repository.contar(filtros)
            return Result.ok(
                ListLogsOutput(
                    items=[LogItem.from_domain(e) for e in filas],
                    total=total, page=dto.page, limit=PAGE_SIZE, total_pages=ceil(total / PAGE_SIZE),
                )
            )
        except Exception as exc:
            return Result.from_exception(exc)


@dataclass
class DocumentoTimelineUseCase:
    """Historia completa de un documento (todos sus logs, del mas antiguo al mas reciente)."""

    repository: LogsRepository

    def execute(self, clave_acceso: str) -> Result[list[LogItem]]:
        try:
            filas = self.repository.listar(LogFiltros(clave_acceso=clave_acceso), page=1, limit=500, ascendente=True)
            return Result.ok([LogItem.from_domain(e) for e in filas])
        except Exception as exc:
            return Result.from_exception(exc)
