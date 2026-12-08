from __future__ import annotations

from dataclasses import dataclass

from src.application.empresas.dtos.get_empresas_dto import GetEmpresaInput, GetEmpresaOutput
from src.application.empresas.ports.empresas_repository import EmpresasRepository
from src.domain.errors.domain_errors import EntityNotFoundError
from src.shared.result import Result


@dataclass
class GetEmpresaUseCase:
    repository: EmpresasRepository

    def execute(self, dto: GetEmpresaInput) -> Result[GetEmpresaOutput]:
        try:
            empresa = self.repository.obtener(id=dto.id, ruc=dto.ruc)
            if empresa is None:
                key = dto.id if dto.id is not None else dto.ruc
                raise EntityNotFoundError("Empresa", key)

            return Result.ok(GetEmpresaOutput.from_domain(empresa))
        except Exception as exc:
            return Result.from_exception(exc)
