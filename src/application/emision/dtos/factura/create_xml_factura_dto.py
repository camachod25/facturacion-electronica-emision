from __future__ import annotations

from dataclasses import dataclass

from src.application.emision.dtos.factura.batch_dto import EmpresaScope
from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class CreateXMLFacturasInput:
    scope: EmpresaScope
    clave_firma: str
    clave_acceso: str | None = None  # con ella solo se firma ese documento; sin ella, todos los PENDIENTE de la empresa

    def __post_init__(self) -> None:
        if not isinstance(self.clave_firma, str) or not self.clave_firma.strip():
            raise DomainValidationError("clave_firma es obligatorio")
