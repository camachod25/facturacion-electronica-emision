from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from src.application.logs.ports.logs_repository import LogFiltros
from src.domain.errors.domain_errors import DomainValidationError
from src.domain.logs.entities.log_entry import NIVELES, LogEntry

PAGE_SIZE = 50


def _fecha(valor: str | None, nombre: str) -> datetime | None:
    if not valor:
        return None
    try:
        return datetime.fromisoformat(valor)
    except ValueError as exc:
        raise DomainValidationError(f"{nombre} invalida. Use YYYY-MM-DD o YYYY-MM-DDTHH:MM:SS.") from exc


@dataclass(frozen=True)
class ListLogsInput:
    page: int = 1
    id: int | None = None
    tipo: str | None = None
    nivel_minimo: str | None = None
    fecha: str | None = None        # un dia completo
    desde: str | None = None
    hasta: str | None = None        # inclusivo si viene solo la fecha
    modulo: str | None = None
    evento: str | None = None
    clave_acceso: str | None = None
    id_empresa: int | None = None
    referencia: str | None = None
    texto: str | None = None
    ascendente: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.page, int) or self.page <= 0:
            raise DomainValidationError("page debe ser un entero positivo.")
        for campo in ("tipo", "nivel_minimo"):
            valor = getattr(self, campo)
            if valor is not None and valor not in NIVELES:
                raise DomainValidationError(f"{campo} debe ser uno de: {', '.join(NIVELES)}.")

    def to_filtros(self) -> LogFiltros:
        desde, hasta = _fecha(self.desde, "desde"), _fecha(self.hasta, "hasta")
        if self.fecha:
            dia = _fecha(self.fecha, "fecha")
            desde, hasta = datetime.combine(dia.date(), datetime.min.time()), None
            hasta = desde + timedelta(days=1)
        elif hasta is not None and self.hasta and len(self.hasta) <= 10:
            hasta = hasta + timedelta(days=1)  # 'hasta=2025-01-31' incluye todo ese dia
        return LogFiltros(
            id=self.id, tipo=self.tipo, nivel_minimo=self.nivel_minimo, desde=desde, hasta=hasta,
            modulo=self.modulo, evento=self.evento, clave_acceso=self.clave_acceso, id_empresa=self.id_empresa,
            referencia=self.referencia, texto=self.texto,
        )


@dataclass(frozen=True)
class LogItem:
    id: int | None
    tipo: str
    fecha: str
    mensaje: str
    modulo: str
    funcion: str | None
    evento: str | None
    clave_acceso: str | None
    id_empresa: int | None
    referencia: str | None
    contexto: dict[str, Any]
    traceback: str | None

    @classmethod
    def from_domain(cls, e: LogEntry, con_traceback: bool = True) -> "LogItem":
        return cls(
            id=e.id, tipo=e.tipo, fecha=e.fecha.isoformat(), mensaje=e.mensaje, modulo=e.modulo,
            funcion=e.funcion, evento=e.evento, clave_acceso=e.clave_acceso, id_empresa=e.id_empresa,
            referencia=e.referencia, contexto=e.contexto,
            traceback=e.traceback if con_traceback else None,
        )


@dataclass(frozen=True)
class ListLogsOutput:
    items: list[LogItem]
    total: int
    page: int
    limit: int
    total_pages: int
