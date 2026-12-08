from __future__ import annotations

from dataclasses import dataclass

from src.application.emision.ports.consulta_documentos_emitidos import ConsultaDocumentosEmitidos
from src.application.establecimientos.ports.establecimientos_repository import (
    EstablecimientosRepository,
)
from src.application.puntos_emision.activos import quedaria_sin_puntos_activos
from src.application.puntos_emision.dtos.delete_puntos_emision_dto import (
    DeletePuntoEmisionInput,
    DeletePuntoEmisionOutput,
)
from src.application.puntos_emision.ports.puntos_emision_repository import (
    PuntosEmisionRepository,
)
from src.domain.errors.domain_errors import DomainValidationError
from src.shared.result import Result


@dataclass
class DeletePuntosEmisionUseCase:
    repository: PuntosEmisionRepository
    establecimientos: EstablecimientosRepository
    documentos: ConsultaDocumentosEmitidos

    def execute(self, dto: DeletePuntoEmisionInput) -> Result[DeletePuntoEmisionOutput]:
        try:
            actual = self.repository.obtener(
                id=dto.id,
                id_establecimiento=dto.id_establecimiento,
                punto_emision=dto.punto_emision,
                ambiente=dto.ambiente,
            )
            if actual is not None:
                self._validar_eliminacion(actual)
                # Por id: con la clave natural sin ambiente se borrarian los puntos de ambos ambientes.
                self.repository.eliminar(id=actual.id)
            else:
                self.repository.eliminar(
                    id=dto.id,
                    id_establecimiento=dto.id_establecimiento,
                    punto_emision=dto.punto_emision,
                )

            if dto.id is not None:
                return Result.ok(DeletePuntoEmisionOutput.success_id(dto.id))

            return Result.ok(
                DeletePuntoEmisionOutput.success_natural_key(
                    dto.id_establecimiento or 0,
                    dto.punto_emision or "",
                )
            )
        except Exception as exc:
            return Result.from_exception(exc)

    def _validar_eliminacion(self, actual) -> None:
        establecimiento = self.establecimientos.obtener(id=actual.id_establecimiento)
        if establecimiento is None:
            return
        if self.documentos.hay_documentos(
            establecimiento.id_empresa,
            str(establecimiento.establecimiento),
            str(actual.punto_emision),
            actual.ambiente.valor,
        ):
            raise DomainValidationError(
                "El punto de emisión tiene documentos emitidos; desactívelo en lugar de eliminarlo."
            )
        if actual.activo and quedaria_sin_puntos_activos(
            self.establecimientos, self.repository, establecimiento.id_empresa, excluyendo_punto=actual.id
        ):
            raise DomainValidationError(
                "No se puede eliminar: es el último punto de emisión activo de la empresa."
            )
