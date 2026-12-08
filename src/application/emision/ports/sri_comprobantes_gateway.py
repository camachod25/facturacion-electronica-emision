from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class RecepcionResult:
    estado: str
    mensaje: str | None


@dataclass(frozen=True)
class AutorizacionResult:
    estado: str
    fecha_autorizacion: str | None
    xml_autorizado: str | None
    mensaje: str | None


class SRIComprobantesGateway(ABC):
    """Puerto de salida para los web services de comprobantes electronicos del SRI."""

    @abstractmethod
    def enviar(self, xml_b64: str, ambiente: int) -> RecepcionResult:
        """Envia el comprobante firmado (base64) a recepcion."""

    @abstractmethod
    def autorizar(self, clave_acceso: str, ambiente: int) -> AutorizacionResult:
        """Consulta la autorizacion de un comprobante recibido."""
