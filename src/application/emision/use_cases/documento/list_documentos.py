from __future__ import annotations

from dataclasses import dataclass
from math import ceil

from src.application.emision.dtos.factura.report_dto import (
    DocumentoReporteFiltrosInput,
    ListEmitidosOutput,
)
from src.application.emision.ports.documento_repository import DocumentoEmitidoRepository, DocumentoFiltros
from src.application.emision.services.empresa_resolver import EmpresaResolver
from src.shared.result import Result


def build_filtros(resolver: EmpresaResolver, dto: DocumentoReporteFiltrosInput) -> DocumentoFiltros:
    # Sin `ruc` no se restringe por empresa (tupla vacia = todas).
    empresas = (resolver.resolver_empresa(dto.ruc).id,) if dto.ruc else ()
    desde, hasta = dto.fechas()
    return DocumentoFiltros(
        empresas=empresas,
        emitido_a=dto.emitido_a or None,
        fecha_desde=desde,
        fecha_hasta=hasta,
        estab=dto.estab or None,
        pto_emi=dto.pto_emi or None,
        secuencial=dto.secuencial or None,
        clave_acceso=dto.clave_acceso or None,
        estados=tuple(dto.estado),
        ambiente=dto.ambiente,
    )


@dataclass
class ListEmitidosUseCase:
    resolver: EmpresaResolver
    repository: DocumentoEmitidoRepository

    def execute(self, dto: DocumentoReporteFiltrosInput) -> Result[ListEmitidosOutput]:
        try:
            filtros = build_filtros(self.resolver, dto)
            size = ListEmitidosOutput.PAGE_SIZE
            items = self.repository.reporte(filtros, page=dto.page, limit=size)
            total = self.repository.contar(filtros)
            return Result.ok(
                ListEmitidosOutput(
                    items=items,
                    page=dto.page,
                    page_size=size,
                    total=total,
                    total_pages=ceil(total / size) if size else 1,
                    totales=self.repository.totales(filtros),
                )
            )
        except Exception as exc:
            return Result.from_exception(exc)
