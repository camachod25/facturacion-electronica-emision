from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

# De donde salen los XML a los que se les genera el RIDE: cada tipo de comprobante emitido.
ORIGENES: tuple[str, ...] = (
    "facturas",
    "notas_credito",
    "notas_debito",
    "liquidaciones",
    "retenciones",
    "guias_remision",
)


@dataclass(frozen=True)
class XmlParaRide:
    id: int
    ruta_xml: str
    clave_acceso: str
    logo: str | None
    # fecha de autorizacion del emitido; acota el repaso periodico
    fecha: datetime | None = None


class XmlsParaRideRepository(ABC):
    """Recorre por lotes los XML autorizados (emitidos AUTORIZADOS) para generar su RIDE."""

    @abstractmethod
    def listar(
        self, origen: str, despues_de_id: int, limite: int, desde: datetime | None = None
    ) -> list[XmlParaRide]:
        """Los XML del origen con id mayor a `despues_de_id`, ordenados por id, como maximo `limite`.

        Con `desde`, solo los guardados desde esa fecha: por su fecha de autorizacion.
        """
