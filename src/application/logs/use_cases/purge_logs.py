from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from src.application.logs.ports.activity_logger import ActivityLogger, NullActivityLogger
from src.application.logs.ports.logs_repository import LogsRepository
from src.domain.errors.domain_errors import DomainValidationError
from src.domain.logs.entities.log_entry import NIVELES
from src.shared.result import Result


@dataclass(frozen=True)
class PurgeLogsInput:
    """Politica de retencion: los logs de nivel `nivel_corto` o inferior se guardan `dias_corto`; el resto `dias_largo`.

    Ejemplo (por defecto): debug/info 30 dias, warning/error/critical 180 dias.
    """

    dias_corto: int = 30
    dias_largo: int = 180
    nivel_corto: str = "info"

    def __post_init__(self) -> None:
        for nombre in ("dias_corto", "dias_largo"):
            valor = getattr(self, nombre)
            if not isinstance(valor, int) or valor < 1:
                raise DomainValidationError(f"{nombre} debe ser un entero mayor a cero.")
        if self.dias_largo < self.dias_corto:
            raise DomainValidationError("dias_largo no puede ser menor que dias_corto.")
        if self.nivel_corto not in NIVELES:
            raise DomainValidationError(f"nivel_corto debe ser uno de: {', '.join(NIVELES)}.")


@dataclass(frozen=True)
class PurgeLogsOutput:
    eliminados_corto: int
    eliminados_largo: int

    @property
    def total(self) -> int:
        return self.eliminados_corto + self.eliminados_largo


@dataclass
class PurgeLogsUseCase:
    repository: LogsRepository
    logger: ActivityLogger = field(default_factory=NullActivityLogger)

    def execute(self, dto: PurgeLogsInput, ahora: datetime | None = None) -> Result[PurgeLogsOutput]:
        try:
            ahora = ahora or datetime.now()
            corto = self.repository.purgar(ahora - timedelta(days=dto.dias_corto), nivel_maximo=dto.nivel_corto)
            largo = self.repository.purgar(ahora - timedelta(days=dto.dias_largo))
            salida = PurgeLogsOutput(corto, largo)
            self.logger.info(
                "logs.purga", f"Purga de logs: {salida.total} eliminado(s)", modulo="logs",
                contexto={"eliminados_corto": corto, "eliminados_largo": largo, "dias_corto": dto.dias_corto,
                          "dias_largo": dto.dias_largo, "nivel_corto": dto.nivel_corto},
            )
            return Result.ok(salida)
        except Exception as exc:
            return Result.from_exception(exc)
