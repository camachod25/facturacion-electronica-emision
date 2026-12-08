from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class Ruc:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self._es_ruc_valido(self.valor.strip()):
            raise DomainValidationError("El RUC debe tener 13 digitos numericos.")
        object.__setattr__(self, "valor", self.valor.strip())

    @classmethod
    def _es_ruc_valido(cls, ruc: str) -> bool:
        # Solo se exige el formato (13 digitos): existen RUC antiguos que no cumplen el digito verificador.
        return len(ruc) == 13 and ruc.isascii() and ruc.isdigit()

    def __str__(self) -> str:
        return self.valor
