from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from typing import Any


class ActivityLogger(ABC):
    """Puerto para registrar la actividad del sistema (se persiste y se puede consultar).

    Nunca debe lanzar excepciones: un fallo al registrar no puede romper la operacion de negocio.
    """

    @abstractmethod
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
        """Registra un evento. `evento` es un codigo estable (p. ej. 'factura.crear_xml.error')."""

    def _caller(self) -> str:
        try:
            return sys._getframe(2).f_code.co_name
        except Exception:  # pragma: no cover
            return ""

    def debug(self, evento: str, mensaje: str, **kw: Any) -> None:
        kw.setdefault("funcion", self._caller())
        self.log("debug", evento, mensaje, **kw)

    def info(self, evento: str, mensaje: str, **kw: Any) -> None:
        kw.setdefault("funcion", self._caller())
        self.log("info", evento, mensaje, **kw)

    def warning(self, evento: str, mensaje: str, **kw: Any) -> None:
        kw.setdefault("funcion", self._caller())
        self.log("warning", evento, mensaje, **kw)

    def error(self, evento: str, mensaje: str, **kw: Any) -> None:
        kw.setdefault("funcion", self._caller())
        self.log("error", evento, mensaje, **kw)

    def critical(self, evento: str, mensaje: str, **kw: Any) -> None:
        kw.setdefault("funcion", self._caller())
        self.log("critical", evento, mensaje, **kw)


class NullActivityLogger(ActivityLogger):
    """Logger que no hace nada (valor por defecto cuando no se inyecta uno)."""

    def log(self, nivel: str, evento: str, mensaje: str, **kw: Any) -> None:
        return None
