from __future__ import annotations

from dataclasses import dataclass

from src.application.emision.ports.consulta_documentos_emitidos import ConsultaDocumentosEmitidos
from src.application.establecimientos.ports.establecimientos_repository import (
    EstablecimientosRepository,
)
from src.application.puntos_emision.activos import quedaria_sin_puntos_activos
from src.application.puntos_emision.dtos.upsert_puntos_emision_dto import (
    UpsertPuntoEmisionInput,
    UpsertPuntoEmisionOutput,
)
from src.application.puntos_emision.ports.puntos_emision_repository import (
    PuntosEmisionRepository,
)
from src.domain.errors.domain_errors import DomainValidationError
from src.domain.puntos_emision.entities.punto_emision import TIPOS_SECUENCIAL
from src.shared.result import Result


@dataclass
class UpsertPuntoEmisionUseCase:
    repository: PuntosEmisionRepository
    establecimientos: EstablecimientosRepository
    documentos: ConsultaDocumentosEmitidos

    def execute(self, dto: UpsertPuntoEmisionInput) -> Result[UpsertPuntoEmisionOutput]:
        try:
            punto_emision = dto.to_domain()
            actual = self._actual(punto_emision)
            if actual is not None:
                self._validar_cambios(actual, punto_emision)
            saved, upserted = self.repository.upsert(punto_emision)
            return Result.ok(UpsertPuntoEmisionOutput.from_domain(saved, upserted))
        except Exception as exc:
            return Result.from_exception(exc)

    def _actual(self, nuevo):
        if nuevo.id is not None:
            por_id = self.repository.obtener(id=nuevo.id)
            if por_id is not None:
                return por_id
        # Un id inexistente no libra de las reglas: el repositorio igual actualiza la fila de la clave natural.
        return self.repository.obtener(
            id_establecimiento=nuevo.id_establecimiento,
            punto_emision=str(nuevo.punto_emision),
            ambiente=nuevo.ambiente.valor,
        )

    def _validar_cambios(self, actual, nuevo) -> None:
        if nuevo.ambiente.valor != actual.ambiente.valor:
            raise DomainValidationError("El ambiente de un punto de emisión no se puede cambiar.")
        if nuevo.id_establecimiento != actual.id_establecimiento:
            raise DomainValidationError("Un punto de emisión no puede cambiar de establecimiento.")
        self._validar_secuenciales(actual, nuevo)
        establecimiento = self.establecimientos.obtener(id=actual.id_establecimiento)
        if establecimiento is None:
            return
        if str(nuevo.punto_emision) != str(actual.punto_emision) and self.documentos.hay_documentos(
            establecimiento.id_empresa,
            str(establecimiento.establecimiento),
            str(actual.punto_emision),
            actual.ambiente.valor,
        ):
            raise DomainValidationError(
                "No se puede cambiar el código: el punto de emisión tiene documentos emitidos."
            )
        if actual.activo and not nuevo.activo and quedaria_sin_puntos_activos(
            self.establecimientos, self.repository, establecimiento.id_empresa, excluyendo_punto=actual.id
        ):
            raise DomainValidationError(
                "No se puede desactivar: es el último punto de emisión activo de la empresa."
            )

    @staticmethod
    def _validar_secuenciales(actual, nuevo) -> None:
        bajan = [
            f"El secuencial de {tipo} no puede bajar de {getattr(actual, tipo).valor} "
            f"(se intentó {getattr(nuevo, tipo).valor})."
            for tipo in TIPOS_SECUENCIAL
            if getattr(nuevo, tipo).valor < getattr(actual, tipo).valor
        ]
        if bajan:
            raise DomainValidationError(" ".join(bajan))
