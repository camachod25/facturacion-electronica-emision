from __future__ import annotations

from dataclasses import dataclass
from math import ceil

from src.application.establecimientos.dtos.list_establecimientos_dto import (
    ListEstablecimientosInput,
    ListEstablecimientosOutput,
)
from src.application.establecimientos.ports.establecimientos_repository import (
    EstablecimientosRepository,
)
from src.shared.result import Result


@dataclass
class ListEstablecimientosUseCase:
    repository: EstablecimientosRepository

    def execute(self, dto: ListEstablecimientosInput) -> Result[ListEstablecimientosOutput]:
        try:
            filters = dto.to_filters()
            page = filters.pop("page")
            limit = filters.pop("limit")

            items = self.repository.listar(page=page, limit=limit, **filters)
            total = self.repository.contar(**filters)
            total_pages = ceil(total / limit) if limit > 0 else 0

            return Result.ok(
                ListEstablecimientosOutput.from_domain(
                    establecimientos=items,
                    total=total,
                    page=page,
                    limit=limit,
                    total_pages=total_pages,
                )
            )
        except Exception as exc:
            return Result.from_exception(exc)
