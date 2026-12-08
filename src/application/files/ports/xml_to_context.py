from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class XMLToContext(ABC):
    """Puerto para transformar XML (o XML b64) a un contexto dict para plantillas."""

    @abstractmethod
    def map_from_b64(self, xml_b64: str, force_lists: tuple[str, ...] = ()) -> dict[str, Any]:
        """Convierte XML en base64 a dict."""

    @abstractmethod
    def map_from_xml(self, xml_text: str, force_lists: tuple[str, ...] = ()) -> dict[str, Any]:
        """Convierte XML en texto a dict."""
