from __future__ import annotations

from abc import ABC

from src.application.emision.ports.documento_repository import (  # noqa: F401  (re-exportados)
    DocumentoEmitidoRepository,
    DocumentoFiltros,
    DocumentoReporteRow,
    DocumentoTotales,
)


class EmisionRepository(DocumentoEmitidoRepository, ABC):
    """Puerto de salida para persistencia y consulta de facturas emitidas."""
