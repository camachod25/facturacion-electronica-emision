from __future__ import annotations

import logging

from src.application.rides.ports.cola_rides import ColaRides

logger = logging.getLogger(__name__)


class CeleryColaRides(ColaRides):
    """Encola la tarea `rides.generar` por nombre (sin importar el modulo de tareas, que depende del container)."""

    def encolar(self, ruta_xml: str, logo: str | None, clave_acceso: str) -> None:
        try:
            from src.infrastructure.tasks.celery_app import celery_app

            celery_app.send_task("rides.generar", args=[ruta_xml, logo, clave_acceso])
        except Exception:
            # Sin broker no se pierde nada: el RIDE se genera y guarda en la primera descarga.
            logger.warning("No se pudo encolar el RIDE de %s", clave_acceso, exc_info=True)
