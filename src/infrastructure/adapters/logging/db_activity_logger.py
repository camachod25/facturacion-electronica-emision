from __future__ import annotations

import logging
import traceback as tb
from datetime import datetime
from typing import Any

from src.application.logs import context
from src.application.logs.ports.activity_logger import ActivityLogger
from src.application.logs.ports.logs_repository import LogsRepository
from src.domain.logs.entities.log_entry import NIVELES, ORDEN_NIVEL, LogEntry

_py_logger = logging.getLogger("sistema_facturacion")
_PY_LEVEL = {
    "debug": logging.DEBUG, "info": logging.INFO, "warning": logging.WARNING,
    "error": logging.ERROR, "critical": logging.CRITICAL,
}
_MAX_MENSAJE = 4000


class DbActivityLogger(ActivityLogger):
    """Guarda en BD los eventos a partir de `nivel_minimo` y siempre los emite por el logging estandar.

    Agrega solas la referencia (request/tarea) y la empresa del contexto actual.
    """

    def __init__(self, repository: LogsRepository, nivel_minimo: str = "info") -> None:
        if nivel_minimo not in NIVELES:
            raise ValueError(f"LOG_DB_LEVEL invalido: {nivel_minimo}. Usa {', '.join(NIVELES)}.")
        self._repository = repository
        self._nivel_minimo = nivel_minimo

    def log(
        self,
        nivel: str,
        evento: str,
        mensaje: str,
        *,
        modulo: str | None = None,
        funcion: str | None = None,
        clave_acceso: str | None = None,
        id_empresa: int | None = None,
        contexto: dict[str, Any] | None = None,
        exc: BaseException | None = None,
    ) -> None:
        try:
            if nivel not in NIVELES:
                nivel = "info"
            traza = "".join(tb.format_exception(exc)) if exc is not None else None
            _py_logger.log(
                _PY_LEVEL[nivel], "[%s] %s%s", evento, mensaje, f" | clave={clave_acceso}" if clave_acceso else "",
                exc_info=exc,
            )
            if ORDEN_NIVEL[nivel] < ORDEN_NIVEL[self._nivel_minimo]:
                return
            self._repository.guardar(
                LogEntry(
                    tipo=nivel,
                    mensaje=mensaje[:_MAX_MENSAJE] or evento,
                    modulo=(modulo or evento.split(".")[0] or "app")[:300],
                    fecha=datetime.now(),
                    funcion=(funcion or None) and funcion[:500],
                    traceback=traza,
                    evento=evento[:150],
                    clave_acceso=clave_acceso,
                    id_empresa=id_empresa if id_empresa is not None else context.id_empresa_actual(),
                    referencia=context.referencia_actual(),
                    contexto=contexto or {},
                )
            )
        except Exception:  # un fallo del log jamas debe afectar la operacion
            _py_logger.exception("No se pudo guardar el log '%s' en la base de datos", evento)
