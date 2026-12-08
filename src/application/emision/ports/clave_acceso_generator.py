from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date


class ClaveAccesoGenerator(ABC):
    """Puerto de salida para generar la clave de acceso de documentos emitidos."""

    @abstractmethod
    def generate(
        self,
        fecha_emision: date,
        cod_doc: str,
        ruc: str,
        ambiente: int,
        estab: str,
        pto_emi: str,
        secuencial: str,
        tipo_emision: int,
    ) -> str:
        """Genera y retorna la clave de acceso (49 digitos)."""
