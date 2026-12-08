from __future__ import annotations

from dataclasses import dataclass

from src.application.puntos_emision.dtos.get_puntos_emision_dto import (
    GetPuntoEmisionInput,
    GetPuntoEmisionOutput,
)
from src.application.puntos_emision.ports.puntos_emision_repository import (
    PuntosEmisionRepository,
)
from src.domain.errors.domain_errors import EntityNotFoundError
from src.shared.result import Result


@dataclass
class GetPuntoEmisionUseCase:
    repository: PuntosEmisionRepository

    def execute(self, dto: GetPuntoEmisionInput) -> Result[GetPuntoEmisionOutput]:
        try:
            item = self.repository.obtener(
                id=dto.id,
                id_establecimiento=dto.id_establecimiento,
                punto_emision=dto.punto_emision,
            )
            if item is None:
                key = dto.id if dto.id is not None else (dto.id_establecimiento, dto.punto_emision)
                raise EntityNotFoundError("PuntoEmision", key)

            return Result.ok(GetPuntoEmisionOutput.from_domain(item))
        except Exception as exc:
            return Result.from_exception(exc)
