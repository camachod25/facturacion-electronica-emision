from __future__ import annotations

from dataclasses import dataclass
from math import ceil

from src.application.puntos_emision.dtos.list_puntos_emision_dto import (
    ListPuntosEmisionInput,
    ListPuntosEmisionOutput,
)
from src.application.puntos_emision.ports.puntos_emision_repository import (
    PuntosEmisionRepository,
)
from src.shared.result import Result


@dataclass
class ListPuntosEmisionUseCase:
    repository: PuntosEmisionRepository

    def execute(self, dto: ListPuntosEmisionInput) -> Result[ListPuntosEmisionOutput]:
        try:
            filters = dto.to_filters()
            page = filters.pop("page")
            limit = filters.pop("limit")

            items = self.repository.listar(page=page, limit=limit, **filters)
            total = self.repository.contar(**filters)
            total_pages = ceil(total / limit) if limit > 0 else 0

            return Result.ok(
                ListPuntosEmisionOutput.from_domain(
                    puntos_emision=items,
                    total=total,
                    page=page,
                    limit=limit,
                    total_pages=total_pages,
                )
            )
        except Exception as exc:
            return Result.from_exception(exc)
