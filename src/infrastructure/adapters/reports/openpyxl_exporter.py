from __future__ import annotations

from io import BytesIO

from src.application.emision.ports.report_exporter import ReportExporter
from src.infrastructure.errors.infrastructure_errors import InfrastructureError


class OpenpyxlReportExporter(ReportExporter):
    def to_xlsx(self, columns: list[str], rows: list[list], sheet_name: str) -> bytes:
        try:
            from openpyxl import Workbook
        except ImportError as exc:
            raise InfrastructureError("openpyxl no está instalado; no se puede exportar a Excel.") from exc

        wb = Workbook()
        ws = wb.active
        ws.title = sheet_name
        ws.append(columns)
        for row in rows:
            ws.append(row)
        buffer = BytesIO()
        wb.save(buffer)
        return buffer.getvalue()
