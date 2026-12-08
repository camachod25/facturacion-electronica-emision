from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal

from src.domain.catalogos.entities.catalogos import (
    CatAmbiente,
    CatCodigoSustento,
    CatDocumentoSustento,
    CatFormaPago,
    CatImpuesto,
    CatImpuestoRetencion,
    CatRetencionIsd,
    CatRetencionIva,
    CatRetencionIvaPreRenta,
    CatRetencionRenta,
    CatTarifaIce,
    CatTarifaIva,
    CatTipoComprobante,
    CatTipoEmision,
    CatTipoIdentificacion,
)

CatalogoNombre = Literal[
    "cat_ambientes",
    "cat_codigo_sustento",
    "cat_documentos_sustento",
    "cat_formas_pago",
    "cat_impuestos",
    "cat_impuestos_retencion",
    "cat_retencion_isd",
    "cat_retencion_iva",
    "cat_retencion_ivapre_renta",
    "cat_retencion_renta",
    "cat_tarifa_ice",
    "cat_tarifa_iva",
    "cat_tipo_comprobantes",
    "cat_tipo_emision",
    "cat_tipo_identificacion",
]

CatalogoEntity = (
    CatAmbiente
    | CatCodigoSustento
    | CatDocumentoSustento
    | CatFormaPago
    | CatImpuesto
    | CatImpuestoRetencion
    | CatRetencionIsd
    | CatRetencionIva
    | CatRetencionIvaPreRenta
    | CatRetencionRenta
    | CatTarifaIce
    | CatTarifaIva
    | CatTipoComprobante
    | CatTipoEmision
    | CatTipoIdentificacion
)


@dataclass(frozen=True)
class CatalogoListResult:
    items: list[CatalogoEntity]
    total: int
    page: int
    limit: int
    total_pages: int


class CatalogosRepository(ABC):
    """Puerto de persistencia para catalogos del SRI."""

    @abstractmethod
    def crear(self, catalogo: CatalogoNombre, entidad: CatalogoEntity) -> CatalogoEntity:
        """Crea un registro del catalogo indicado y lo retorna."""

    @abstractmethod
    def obtener(
        self, catalogo: CatalogoNombre, clave: int | str
    ) -> CatalogoEntity | None:
        """Obtiene un registro por su clave primaria."""

    @abstractmethod
    def listar(
        self,
        catalogo: CatalogoNombre,
        filtros: dict[str, object] | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> CatalogoListResult:
        """Lista catalogos con filtros opcionales y paginacion."""

    @abstractmethod
    def eliminar(self, catalogo: CatalogoNombre, clave: int | str) -> bool:
        """Elimina un registro por su clave primaria."""
