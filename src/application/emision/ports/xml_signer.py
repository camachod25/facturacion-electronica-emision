from __future__ import annotations

from abc import ABC, abstractmethod


class XMLSigner(ABC):
    """Puerto de salida para firmar el XML de documentos emitidos."""

    @abstractmethod
    def sign(self, xml: str, p12: bytes, password: str) -> str:
        """Firma el XML (XAdES-BES) con el certificado PKCS#12 y retorna el XML firmado."""
