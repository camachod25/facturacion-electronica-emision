from __future__ import annotations

from datetime import datetime

from src.application.rides.ports.xmls_para_ride_repository import XmlParaRide, XmlsParaRideRepository


class InMemoryXmlsParaRideRepository(XmlsParaRideRepository):
    def __init__(self) -> None:
        self.por_origen: dict[str, list[XmlParaRide]] = {}

    def agregar(self, origen: str, xml: XmlParaRide) -> None:
        self.por_origen.setdefault(origen, []).append(xml)

    def listar(
        self, origen: str, despues_de_id: int, limite: int, desde: datetime | None = None
    ) -> list[XmlParaRide]:
        filas = sorted(
            (
                x for x in self.por_origen.get(origen, [])
                if x.id > despues_de_id and (desde is None or (x.fecha is not None and x.fecha >= desde))
            ),
            key=lambda x: x.id,
        )
        return filas[:limite]
