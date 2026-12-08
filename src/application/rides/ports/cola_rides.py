from __future__ import annotations

from abc import ABC, abstractmethod


class ColaRides(ABC):
    """Puerto para pedir que el RIDE de un XML se genere y guarde en segundo plano.

    Nunca debe lanzar excepciones: si no se puede encolar, el RIDE se genera igual la primera vez que se descargue.
    """

    @abstractmethod
    def encolar(self, ruta_xml: str, logo: str | None, clave_acceso: str) -> None:
        """Pide generar el RIDE del XML guardado en `ruta_xml` (si aun no esta guardado)."""


class ColaRidesNula(ColaRides):
    """No encola nada (pruebas y backend en memoria)."""

    def encolar(self, ruta_xml: str, logo: str | None, clave_acceso: str) -> None:
        return None
