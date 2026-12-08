from __future__ import annotations

from abc import ABC, abstractmethod


class ReportExporter(ABC):
    """Puerto de salida para exportar reportes tabulares."""

    @abstractmethod
    def to_xlsx(self, columns: list[str], rows: list[list], sheet_name: str) -> bytes:
        """Genera un archivo Excel (.xlsx) con las columnas y filas dadas."""
