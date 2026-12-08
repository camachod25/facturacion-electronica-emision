from __future__ import annotations

from dataclasses import dataclass

from src.application.establecimientos.dtos.get_establecimientos_dto import (
    GetEstablecimientoInput,
    GetEstablecimientoOutput,
)
from src.application.establecimientos.ports.establecimientos_repository import (
    EstablecimientosRepository,
)
from src.domain.errors.domain_errors import EntityNotFoundError
from src.shared.result import Result


@dataclass
class GetEstablecimientoUseCase:
    repository: EstablecimientosRepository

    def execute(self, dto: GetEstablecimientoInput) -> Result[GetEstablecimientoOutput]:
        try:
            item = self.repository.obtener(
                id=dto.id,
                id_empresa=dto.id_empresa,
                establecimiento=dto.establecimiento,
            )
            if item is None:
                key = dto.id if dto.id is not None else (dto.id_empresa, dto.establecimiento)
                raise EntityNotFoundError("Establecimiento", key)

            return Result.ok(GetEstablecimientoOutput.from_domain(item))
        except Exception as exc:
            return Result.from_exception(exc)
