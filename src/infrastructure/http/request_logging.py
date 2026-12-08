from __future__ import annotations

import time
import uuid
from typing import Any, Callable

from flask import Flask, g, request

from src.application.logs import context

HEADER = "X-Request-ID"
# Rutas de consulta de logs: sus respuestas exitosas no se registran para no generar ruido.
_SIN_RUIDO = ("/api/logs",)


def register_request_logging(app: Flask, get_logger: Callable[[], Any]) -> None:
    """Asigna una referencia a cada request y registra su resultado (nunca el cuerpo: puede traer claves)."""

    @app.before_request
    def _inicio():
        g.log_inicio = time.perf_counter()
        g.log_referencia = (request.headers.get(HEADER) or uuid.uuid4().hex)[:100]
        context.set_referencia(g.log_referencia)
        context.set_id_empresa(None)

    @app.after_request
    def _fin(response):
        response.headers[HEADER] = getattr(g, "log_referencia", "")
        status = response.status_code
        if status < 400 and request.path.startswith(_SIN_RUIDO):
            return response
        nivel = "error" if status >= 500 else "warning" if status >= 400 else "debug"
        duracion = round((time.perf_counter() - getattr(g, "log_inicio", time.perf_counter())) * 1000)
        get_logger().log(
            nivel, "http.request", f"{request.method} {request.path} -> {status}",
            modulo="http", funcion=request.endpoint,
            contexto={
                "metodo": request.method, "ruta": request.path, "status": status, "duracion_ms": duracion,
                "ip": request.headers.get("X-Forwarded-For", request.remote_addr),
            },
        )
        return response

    @app.teardown_request
    def _limpiar(_exc):
        context.set_referencia(None)
        context.set_id_empresa(None)
