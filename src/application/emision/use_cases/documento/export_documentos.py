from __future__ import annotations

import base64
from dataclasses import dataclass

from src.application.emision.dtos.factura.report_dto import (
    MAX_DIAS_EXPORTACION,
    ExportEmitidosOutput,
    DocumentoReporteFiltrosInput,
)
from src.application.emision.ports.documento_repository import DocumentoEmitidoRepository, DocumentoFiltros, DocumentoReporteRow
from src.application.emision.ports.report_exporter import ReportExporter
from src.application.emision.services.empresa_resolver import EmpresaResolver
from src.application.emision.specs import DocumentoSpec
from src.application.emision.use_cases.documento.list_documentos import build_filtros
from src.domain.errors.domain_errors import DomainValidationError
from src.shared.result import Result

_XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
_EXPORT_BATCH = 500


@dataclass
class ExportEmitidosUseCase:
    spec: DocumentoSpec
    resolver: EmpresaResolver
    repository: DocumentoEmitidoRepository
    exporter: ReportExporter

    def execute(self, dto: DocumentoReporteFiltrosInput) -> Result[ExportEmitidosOutput]:
        try:
            desde, hasta = dto.fechas()
            if desde is None or hasta is None or (hasta - desde).days > MAX_DIAS_EXPORTACION:
                raise DomainValidationError("No puede exportar mas de 3 meses")

            return Result.ok(self.generar(build_filtros(self.resolver, dto)))
        except Exception as exc:
            return Result.from_exception(exc)

    def generar(self, filtros: DocumentoFiltros) -> ExportEmitidosOutput:
        """El Excel de todos los documentos que cumplen `filtros`, leidos por lotes.

        Sin `ruc` el filtro de empresas queda vacio y se exportan las de todas las empresas (el rango de fechas sigue
        siendo obligatorio y acotado a MAX_DIAS_EXPORTACION)."""
        filas: list[DocumentoReporteRow] = []
        page = 1
        while True:
            lote = self.repository.reporte(filtros, page=page, limit=_EXPORT_BATCH)
            filas.extend(lote)
            if len(lote) < _EXPORT_BATCH:
                break
            page += 1

        columnas = list(self.spec.reporte_columnas)
        contenido = self.exporter.to_xlsx(
            columnas, [[fila.valores.get(c) for c in columnas] for fila in filas], self.spec.reporte_hoja
        )
        return ExportEmitidosOutput(
            filename=self.spec.reporte_archivo,
            mime=_XLSX_MIME,
            content=base64.b64encode(contenido).decode("ascii"),
        )
