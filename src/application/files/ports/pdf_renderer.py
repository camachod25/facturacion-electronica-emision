from __future__ import annotations

from abc import ABC, abstractmethod

class PDFRenderer(ABC):
    """Puerto de salida para crear PDF a partir del XML de la Factura"""

    @abstractmethod
    def render_html(self, template: str, context: dict) -> str:
        """Método que renderiza un html."""

    @abstractmethod
    def render_pdf(self, template:str, context: dict) -> str:
        """Método que renderiza un pdf."""
