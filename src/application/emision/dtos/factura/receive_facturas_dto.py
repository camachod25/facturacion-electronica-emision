from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.application.emision.dtos.factura.batch_dto import EmpresaScope
from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class ReceiveDocumentosInput:
    scope: EmpresaScope
    facturas: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not isinstance(self.facturas, list) or not self.facturas:
            raise DomainValidationError("facturas es obligatorio")


# Nombre historico (facturas)
ReceiveFacturasInput = ReceiveDocumentosInput
