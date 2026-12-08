from __future__ import annotations

from dataclasses import dataclass

from src.application.emision.ports.consulta_documentos_emitidos import ConsultaDocumentosEmitidos
from src.application.establecimientos.dtos.upsert_establecimientos_dto import (
    UpsertEstablecimientoInput,
    UpsertEstablecimientoOutput,
)
from src.application.establecimientos.ports.establecimientos_repository import (
    EstablecimientosRepository,
)
from src.application.puntos_emision.activos import quedaria_sin_puntos_activos
from src.application.puntos_emision.ports.puntos_emision_repository import PuntosEmisionRepository
from src.domain.errors.domain_errors import DomainValidationError
from src.shared.result import Result


@dataclass
class UpsertEstablecimientoUseCase:
    repository: EstablecimientosRepository
    puntos: PuntosEmisionRepository
    documentos: ConsultaDocumentosEmitidos

    def execute(self, dto: UpsertEstablecimientoInput) -> Result[UpsertEstablecimientoOutput]:
        try:
            establecimiento = dto.to_domain()
            actual = self._actual(establecimiento)
            if actual is not None:
                self._validar_cambios(actual, establecimiento)
            saved, upserted = self.repository.upsert(establecimiento)
            return Result.ok(UpsertEstablecimientoOutput.from_domain(saved, upserted))
        except Exception as exc:
            return Result.from_exception(exc)

    def _actual(self, nuevo):
        if nuevo.id is not None:
            por_id = self.repository.obtener(id=nuevo.id)
            if por_id is not None:
                return por_id
        # Un id inexistente no libra de las reglas: el repositorio igual actualiza la fila de la clave natural.
        return self.repository.obtener(id_empresa=nuevo.id_empresa, establecimiento=str(nuevo.establecimiento))

    def _validar_cambios(self, actual, nuevo) -> None:
        if nuevo.id_empresa != actual.id_empresa:
            raise DomainValidationError("Un establecimiento no puede cambiar de empresa.")
        codigo_viejo = str(actual.establecimiento)
        if str(nuevo.establecimiento) != codigo_viejo:
            if self.documentos.hay_documentos(actual.id_empresa, codigo_viejo):
                raise DomainValidationError(
                    "No se puede cambiar el código: el establecimiento tiene documentos emitidos."
                )
        if actual.activo and not nuevo.activo:
            if quedaria_sin_puntos_activos(
                self.repository, self.puntos, actual.id_empresa, excluyendo_establecimiento=actual.id
            ):
                raise DomainValidationError(
                    "No se puede desactivar: es el último punto de emisión activo de la empresa."
                )
