from __future__ import annotations

from dataclasses import dataclass
import re

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class PeriodoFiscalRetencion:
    valor: str

    _PATRON = re.compile(r"^(\d{4}-(0[1-9]|1[0-2])|(0[1-9]|1[0-2])/\d{4}|\d{6})$")

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DomainValidationError("Periodo fiscal obligatorio.")
        valor_limpio = self.valor.strip()
        if len(valor_limpio) > 8:
            raise DomainValidationError("Periodo fiscal invalido. Maximo 8 caracteres segun BD.")
        if not self._PATRON.match(valor_limpio):
            raise DomainValidationError(
                "Periodo fiscal invalido. Use YYYY-MM, MM/YYYY o YYYYMM."
            )
