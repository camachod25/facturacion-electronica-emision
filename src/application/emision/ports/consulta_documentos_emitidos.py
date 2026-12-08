from __future__ import annotations

from abc import ABC, abstractmethod


class ConsultaDocumentosEmitidos(ABC):
    @abstractmethod
    def hay_documentos(
        self,
        id_empresa: int,
        estab: str,
        pto_emi: str | None = None,
        ambiente: int | None = None,
    ) -> bool:
        """True si algun comprobante (de cualquiera de los seis tipos y en cualquier estado) de la empresa
        usa ese establecimiento y, si se dan, ese punto de emision y ambiente."""
