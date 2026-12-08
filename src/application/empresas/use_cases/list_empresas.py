from __future__ import annotations

from dataclasses import dataclass
from math import ceil

from src.application.empresas.dtos.list_empresas_dto import (
    ListEmpresasInput,
    ListEmpresasOutput,
)
from src.application.empresas.ports.empresas_repository import EmpresasRepository
from src.shared.result import Result


@dataclass
class ListEmpresasUseCase:
    repository: EmpresasRepository

    def execute(self, dto: ListEmpresasInput) -> Result[ListEmpresasOutput]:
        try:
            filters = dto.to_filters()
            page = filters.pop("page")
            limit = filters.pop("limit")

            items = self.repository.listar(page=page, limit=limit, **filters)
            total = self.repository.contar(**filters)
            total_pages = ceil(total / limit) if limit > 0 else 0

            return Result.ok(
                ListEmpresasOutput.from_domain(
                    empresas=items,
                    total=total,
                    page=page,
                    limit=limit,
                    total_pages=total_pages,
                )
            )
        except Exception as exc:
            return Result.from_exception(exc)
