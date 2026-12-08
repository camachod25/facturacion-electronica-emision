from __future__ import annotations

from dataclasses import dataclass

from src.application.empresas.dtos.delete_empresas_dto import (
    DeleteEmpresaInput,
    DeleteEmpresaOutput,
)
from src.application.empresas.ports.empresas_repository import EmpresasRepository
from src.shared.result import Result


@dataclass
class DeleteEmpresasUseCase:
    repository: EmpresasRepository

    def execute(self, dto: DeleteEmpresaInput) -> Result[DeleteEmpresaOutput]:
        try:
            self.repository.eliminar(id=dto.id, ruc=dto.ruc)

            if dto.id is not None:
                return Result.ok(DeleteEmpresaOutput.success_id(dto.id))

            return Result.ok(DeleteEmpresaOutput.success_ruc(dto.ruc or ""))
        except Exception as exc:
            return Result.from_exception(exc)
