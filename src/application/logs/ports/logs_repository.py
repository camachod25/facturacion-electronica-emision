from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from src.domain.logs.entities.log_entry import LogEntry


@dataclass(frozen=True)
class LogFiltros:
    id: int | None = None
    tipo: str | None = None          # nivel exacto
    nivel_minimo: str | None = None  # este nivel o superior
    desde: datetime | None = None
    hasta: datetime | None = None    # exclusivo
    modulo: str | None = None
    evento: str | None = None        # prefijo: 'factura.' trae todos los de factura
    clave_acceso: str | None = None
    id_empresa: int | None = None
    referencia: str | None = None
    texto: str | None = None         # busqueda en el mensaje


class LogsRepository(ABC):
    @abstractmethod
    def guardar(self, entry: LogEntry) -> LogEntry:
        """Persiste un log y lo devuelve con su id."""

    @abstractmethod
    def listar(self, filtros: LogFiltros, page: int = 1, limit: int = 50, ascendente: bool = False) -> list[LogEntry]:
        """Lista logs (mas recientes primero por defecto)."""

    @abstractmethod
    def contar(self, filtros: LogFiltros) -> int:
        """Cuenta logs que cumplen los filtros."""

    @abstractmethod
    def purgar(self, antes_de: datetime, nivel_maximo: str | None = None) -> int:
        """Elimina logs anteriores a la fecha (opcionalmente solo hasta cierto nivel). Retorna cuantos."""
