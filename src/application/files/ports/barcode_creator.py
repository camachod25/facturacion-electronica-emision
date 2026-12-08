from __future__ import annotations

from abc import ABC, abstractmethod


class BarcodeCreator(ABC):
    """Puerto para generar imagenes de codigo de barras en base64."""

    @abstractmethod
    def create_code128_b64(self, value: str) -> str:
        """Genera un codigo de barras CODE128 y retorna su imagen PNG en base64."""

