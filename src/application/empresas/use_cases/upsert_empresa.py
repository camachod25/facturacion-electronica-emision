from __future__ import annotations

from dataclasses import dataclass

from src.application.empresas.dtos.upsert_empresas_dto import (
    UpsertEmpresaInput,
    UpsertEmpresaOutput,
)
from src.application.empresas.ports.empresas_repository import EmpresasRepository
from src.shared.result import Result


@dataclass
class UpsertEmpresaUseCase:
    repository: EmpresasRepository

    def execute(self, dto: UpsertEmpresaInput) -> Result[UpsertEmpresaOutput]:
        try:
            empresa = dto.to_domain()
            saved, upserted = self.repository.upsert(empresa)
            return Result.ok(UpsertEmpresaOutput.from_domain(saved, upserted))
        except Exception as exc:
            return Result.from_exception(exc)
