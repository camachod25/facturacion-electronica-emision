from __future__ import annotations

from dataclasses import dataclass, replace

from src.application.empresas.ports.empresas_repository import EmpresasRepository
from src.application.logs.ports.activity_logger import ActivityLogger
from src.domain.empresas.entities.empresa import Empresa
from src.domain.errors.domain_errors import DomainError, EntityNotFoundError
from src.shared.result import Result


@dataclass
class EliminarClaveFirmaUseCase:
    """Borra la clave cifrada de la firma de una empresa: desde entonces cada emision debe enviar clave_firma."""

    repository: EmpresasRepository
    logger: ActivityLogger

    def execute(self, ruc: str) -> Result[Empresa]:
        try:
            actual = self.repository.obtener(ruc=ruc)
            if actual is None:
                raise EntityNotFoundError("Empresa", ruc)
            self.repository.guardar_clave_firma(actual.id, None)
        except DomainError as exc:
            return Result.from_exception(exc)
        self.logger.info(
            "empresa.firma_clave_eliminada",
            f"Clave guardada de la firma de la empresa {actual.ruc} eliminada",
            modulo="empresas",
            id_empresa=actual.id,
        )
        return Result.ok(replace(actual, firma_clave_cifrada=None))
