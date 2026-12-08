from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime

from src.application.emision.services.ride_builder import RideBuilder
from src.application.rides.ports.xmls_para_ride_repository import ORIGENES, XmlsParaRideRepository
from src.domain.errors.domain_errors import DomainValidationError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LoteRidesOutput:
    origen: str
    revisados: int
    generados: int
    errores: list[dict] = field(default_factory=list)
    ultimo_id: int | None = None  # None: ya no quedan XML en este origen

    @property
    def terminado(self) -> bool:
        return self.ultimo_id is None


@dataclass
class GenerarRidesHistoricosUseCase:
    """Genera el RIDE de un lote de XML ya guardados que aun no lo tienen (los que ya lo tienen se saltan).

    Se recorre por id para poder retomarlo: volver a correrlo desde 0 solo genera lo que falte. Con `desde` solo
    revisa los XML guardados desde esa fecha (el repaso periodico).
    """

    xmls: XmlsParaRideRepository
    ride_builder: RideBuilder

    def execute(
        self, origen: str, despues_de_id: int = 0, limite: int = 50, desde: datetime | None = None
    ) -> LoteRidesOutput:
        if origen not in ORIGENES:
            raise DomainValidationError(f"Origen '{origen}' no valido. Opciones: {', '.join(ORIGENES)}.")

        lote = self.xmls.listar(origen, despues_de_id, limite, desde)
        generados = 0
        errores: list[dict] = []
        for xml in lote:
            try:
                if self.ride_builder.generar_si_falta(xml.ruta_xml, xml.logo, xml.clave_acceso):
                    generados += 1
            except Exception as exc:  # un XML roto no detiene el resto del lote
                logger.warning("No se pudo generar el RIDE de %s (%s)", xml.clave_acceso, origen, exc_info=True)
                errores.append({"clave_acceso": xml.clave_acceso, "error": str(exc)})

        ultimo_id = lote[-1].id if len(lote) == limite else None
        return LoteRidesOutput(origen, len(lote), generados, errores, ultimo_id)
