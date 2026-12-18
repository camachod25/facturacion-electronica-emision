from __future__ import annotations

from dataclasses import dataclass

from src.application.emision.dtos.factura.batch_dto import EmpresaScope
from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class CreateXMLFacturasInput:
    scope: EmpresaScope
    # None = usar la clave guardada (cifrada) de la empresa, si la tiene.
    clave_firma: str | None = None
    clave_acceso: str | None = None  # con ella solo se firma ese documento; sin ella, todos los PENDIENTE de la empresa

    def __post_init__(self) -> None:
        if self.clave_firma is not None and (not isinstance(self.clave_firma, str) or not self.clave_firma.strip()):
            raise DomainValidationError("clave_firma debe ser texto no vacío.")
