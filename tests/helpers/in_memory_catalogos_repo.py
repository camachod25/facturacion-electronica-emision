from __future__ import annotations

from dataclasses import replace
from typing import Any

from src.application.catalogos.ports.catalogos_repository import (
    CatalogoEntity,
    CatalogoListResult,
    CatalogoNombre,
    CatalogosRepository,
)
from src.domain.catalogos.entities.catalogos import CatRetencionRenta


class InMemoryCatalogosStubRepository(CatalogosRepository):
    def __init__(self) -> None:
        self._data: dict[CatalogoNombre, dict[int | str, CatalogoEntity]] = {
            "cat_ambientes": {},
            "cat_codigo_sustento": {},
            "cat_documentos_sustento": {},
            "cat_formas_pago": {},
            "cat_impuestos": {},
            "cat_impuestos_retencion": {},
            "cat_retencion_isd": {},
            "cat_retencion_iva": {},
            "cat_retencion_ivapre_renta": {},
            "cat_retencion_renta": {},
            "cat_tarifa_ice": {},
            "cat_tarifa_iva": {},
            "cat_tipo_comprobantes": {},
            "cat_tipo_emision": {},
            "cat_tipo_identificacion": {},
        }
        self._retencion_renta_seq = 1

    def crear(self, catalogo: CatalogoNombre, entidad: CatalogoEntity) -> CatalogoEntity:
        key = self._extract_key(catalogo, entidad)
        entity_to_store = entidad

        if catalogo == "cat_retencion_renta" and key is None:
            key = self._retencion_renta_seq
            self._retencion_renta_seq += 1
            entity_to_store = replace(entidad, id=key)

        self._data[catalogo][key] = entity_to_store
        return entity_to_store

    def obtener(self, catalogo: CatalogoNombre, clave: int | str) -> CatalogoEntity | None:
        return self._data[catalogo].get(clave)

    def listar(
        self,
        catalogo: CatalogoNombre,
        filtros: dict[str, object] | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> CatalogoListResult:
        records = list(self._data[catalogo].values())
        filtros = filtros or {}

        for campo, valor in filtros.items():
            records = [r for r in records if self._matches(r, campo, valor)]

        total = len(records)
        page = max(1, int(page))
        limit = max(1, int(limit))
        start = (page - 1) * limit
        end = start + limit
        total_pages = (total + limit - 1) // limit if total else 0

        return CatalogoListResult(
            items=records[start:end],
            total=total,
            page=page,
            limit=limit,
            total_pages=total_pages,
        )

    def eliminar(self, catalogo: CatalogoNombre, clave: int | str) -> bool:
        if clave not in self._data[catalogo]:
            return False
        del self._data[catalogo][clave]
        return True

    @staticmethod
    def _extract_key(catalogo: CatalogoNombre, entidad: CatalogoEntity) -> int | str | None:
        if catalogo == "cat_retencion_renta":
            return entidad.id if isinstance(entidad, CatRetencionRenta) else None
        return getattr(entidad, "codigo").valor

    @staticmethod
    def _matches(entidad: CatalogoEntity, campo: str, valor: Any) -> bool:
        current = getattr(entidad, campo, None)
        if hasattr(current, "valor"):
            current = current.valor
        return current == valor
