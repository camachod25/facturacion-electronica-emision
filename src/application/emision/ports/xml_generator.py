from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from src.domain.emision.entities.factura import Factura
from src.domain.empresas.entities.empresa import Empresa


class XMLGenerator(ABC):
    """Puerto de salida para generar el XML (sin firmar) de documentos emitidos."""

    @abstractmethod
    def generate_factura(
        self,
        factura: Factura,
        empresa: Empresa,
        dir_establecimiento: str | None,
    ) -> str:
        """Genera y retorna el XML de la factura segun el XSD del SRI."""

    @abstractmethod
    def generate_nota_credito(self, nota: Any, empresa: Empresa, dir_establecimiento: str | None) -> str:
        """Genera y retorna el XML de la nota de credito segun el XSD del SRI."""

    @abstractmethod
    def generate_nota_debito(self, nota: Any, empresa: Empresa, dir_establecimiento: str | None) -> str:
        """Genera y retorna el XML de la nota de debito segun el XSD del SRI."""

    @abstractmethod
    def generate_liquidacion(self, liquidacion: Any, empresa: Empresa, dir_establecimiento: str | None) -> str:
        """Genera y retorna el XML de la liquidacion de compra segun el XSD del SRI."""

    @abstractmethod
    def generate_retencion(self, retencion: Any, empresa: Empresa, dir_establecimiento: str | None) -> str:
        """Genera y retorna el XML del comprobante de retencion segun el XSD del SRI."""

    @abstractmethod
    def generate_guia_remision(self, guia: Any, empresa: Empresa, dir_establecimiento: str | None) -> str:
        """Genera y retorna el XML de la guia de remision segun el XSD del SRI."""
