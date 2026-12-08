from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class ObligadoContabilidadEmpresa:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str):
            raise DomainValidationError("obligado_contabilidad invalido.")
        valor = self.valor.strip().upper()
        if valor not in {"SI", "NO"}:
            raise DomainValidationError("obligado_contabilidad debe ser 'SI' o 'NO'.")
        object.__setattr__(self, "valor", valor)

    def __str__(self) -> str:
        return self.valor


@dataclass(frozen=True)
class ContribuyenteRimpeEmpresa:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DomainValidationError("contribuyente_rimpe invalido.")
        valor = self.valor.strip()
        if len(valor) > 27:
            raise DomainValidationError("contribuyente_rimpe excede la longitud maxima de 27.")
        object.__setattr__(self, "valor", valor)

    def __str__(self) -> str:
        return self.valor


@dataclass(frozen=True)
class GranContribuyenteEmpresa:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DomainValidationError("gran_contribuyente invalido.")
        valor = self.valor.strip()
        if len(valor) > 300:
            raise DomainValidationError("gran_contribuyente excede la longitud maxima de 300.")
        object.__setattr__(self, "valor", valor)

    def __str__(self) -> str:
        return self.valor
