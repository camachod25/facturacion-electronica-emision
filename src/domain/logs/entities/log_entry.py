from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from src.domain.errors.domain_errors import DomainValidationError

NIVELES = ("debug", "info", "warning", "error", "critical")
ORDEN_NIVEL = {nivel: i for i, nivel in enumerate(NIVELES)}


@dataclass(frozen=True)
class LogEntry:
    """Registro de actividad. `tipo` es el nivel (misma columna que el sistema anterior)."""

    tipo: str
    mensaje: str
    modulo: str
    fecha: datetime
    id: int | None = None
    funcion: str | None = None
    traceback: str | None = None
    evento: str | None = None
    clave_acceso: str | None = None
    id_empresa: int | None = None
    referencia: str | None = None
    contexto: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.tipo not in NIVELES:
            raise DomainValidationError(f"tipo debe ser uno de: {', '.join(NIVELES)}.")
        if not isinstance(self.mensaje, str) or not self.mensaje.strip():
            raise DomainValidationError("mensaje es obligatorio.")
        if not isinstance(self.modulo, str) or not self.modulo.strip():
            raise DomainValidationError("modulo es obligatorio.")
        if not isinstance(self.fecha, datetime):
            raise DomainValidationError("fecha debe ser datetime.")
