from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import ClassVar

from src.application.emision.dtos.factura.batch_dto import EmpresaScope
from src.application.emision.ports.documento_repository import DocumentoReporteRow, DocumentoTotales
from src.domain.errors.domain_errors import DomainValidationError

MAX_DIAS_EXPORTACION = 100


def _parse_fecha(valor: str | date | None, nombre: str) -> date | None:
    if valor in (None, ""):
        return None
    if isinstance(valor, date):
        return valor
    try:
        return datetime.strptime(valor, "%Y-%m-%d").date()
    except ValueError as exc:
        raise DomainValidationError(f"{nombre} invalida. Formato: YYYY-MM-DD.") from exc


@dataclass(frozen=True)
class DocumentoReporteFiltrosInput:
    """Filtros del reporte. `ruc` limita a una empresa; sin `ruc` se consultan todas."""

    ruc: str | None = None
    emitido_a: str | None = None
    fecha_desde: str | None = None
    fecha_hasta: str | None = None
    estab: str | None = None
    pto_emi: str | None = None
    secuencial: str | None = None
    clave_acceso: str | None = None
    estado: tuple[str, ...] = ()
    ambiente: int | None = None
    page: int = 1

    def __post_init__(self) -> None:
        if not isinstance(self.page, int) or self.page <= 0:
            raise DomainValidationError("page debe ser un entero positivo.")

    def fechas(self) -> tuple[date | None, date | None]:
        return _parse_fecha(self.fecha_desde, "fecha_desde"), _parse_fecha(self.fecha_hasta, "fecha_hasta")


@dataclass(frozen=True)
class ListEmitidosOutput:
    items: list[DocumentoReporteRow]
    page: int
    page_size: int
    total: int
    total_pages: int
    totales: DocumentoTotales

    PAGE_SIZE: ClassVar[int] = 20


@dataclass(frozen=True)
class ExportEmitidosOutput:
    filename: str
    mime: str
    content: str
