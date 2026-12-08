from __future__ import annotations

from dataclasses import dataclass

from src.application.emision.ports.consulta_documentos_emitidos import ConsultaDocumentosEmitidos
from src.application.establecimientos.dtos.delete_establecimientos_dto import (
    DeleteEstablecimientoInput,
    DeleteEstablecimientoOutput,
)
from src.application.establecimientos.ports.establecimientos_repository import (
    EstablecimientosRepository,
)
from src.application.puntos_emision.activos import quedaria_sin_puntos_activos
from src.application.puntos_emision.ports.puntos_emision_repository import PuntosEmisionRepository
from src.domain.errors.domain_errors import DomainValidationError
from src.shared.result import Result


@dataclass
class DeleteEstablecimientosUseCase:
    repository: EstablecimientosRepository
    puntos: PuntosEmisionRepository
    documentos: ConsultaDocumentosEmitidos

    def execute(self, dto: DeleteEstablecimientoInput) -> Result[DeleteEstablecimientoOutput]:
        try:
            actual = self.repository.obtener(
                id=dto.id, id_empresa=dto.id_empresa, establecimiento=dto.establecimiento
            )
            if actual is not None:
                self._validar_eliminacion(actual)
                self._eliminar_puntos(actual.id)

            self.repository.eliminar(
                id=dto.id,
                id_empresa=dto.id_empresa,
                establecimiento=dto.establecimiento,
            )

            if dto.id is not None:
                return Result.ok(DeleteEstablecimientoOutput.success_id(dto.id))

            return Result.ok(
                DeleteEstablecimientoOutput.success_natural_key(
                    dto.id_empresa or 0,
                    dto.establecimiento or "",
                )
            )
        except Exception as exc:
            return Result.from_exception(exc)

    def _validar_eliminacion(self, actual) -> None:
        if self.documentos.hay_documentos(actual.id_empresa, str(actual.establecimiento)):
            raise DomainValidationError(
                "El establecimiento tiene documentos emitidos; desactívelo en lugar de eliminarlo."
            )
        if quedaria_sin_puntos_activos(
            self.repository, self.puntos, actual.id_empresa, excluyendo_establecimiento=actual.id
        ):
            raise DomainValidationError(
                "No se puede eliminar: es el último punto de emisión activo de la empresa."
            )

    def _eliminar_puntos(self, id_establecimiento: int) -> None:
        while True:
            puntos = self.puntos.listar(page=1, limit=100, id_establecimiento=id_establecimiento)
            if not puntos:
                return
            for punto in puntos:
                self.puntos.eliminar(id=punto.id)
