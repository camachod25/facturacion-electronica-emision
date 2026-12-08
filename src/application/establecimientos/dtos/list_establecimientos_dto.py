from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from src.domain.errors.domain_errors import DomainValidationError
from src.domain.establecimientos.entities.establecimiento import Establecimiento


def _validate_positive_integer(value: int | None, nombre: str) -> None:
    if value is None:
        return
    if not isinstance(value, int) or value <= 0:
        raise DomainValidationError(f"{nombre} debe ser un entero positivo.")


def _optional_filters(payload: dict) -> dict:
    return {k: v for k, v in payload.items() if v is not None}


@dataclass(frozen=True)
class ListEstablecimientosInput:
    page: int = 1
    id_empresa: int | None = None
    establecimiento: str | None = None
    alias: str | None = None
    direccion: str | None = None
    _limit: ClassVar[int] = 20

    def __post_init__(self) -> None:
        _validate_positive_integer(self.page, "page")
        _validate_positive_integer(self.id_empresa, "id_empresa")

    def to_filters(self) -> dict[str, object]:
        return _optional_filters(
            {
                "page": self.page,
                "limit": self._limit,
                "id_empresa": self.id_empresa,
                "establecimiento": self.establecimiento,
                "alias": self.alias,
                "direccion": self.direccion,
            }
        )


@dataclass(frozen=True)
class EstablecimientoItem:
    id: int
    id_empresa: int
    establecimiento: str
    alias: str
    direccion: str
    activo: bool

    @classmethod
    def from_domain(cls, establecimiento: Establecimiento) -> "EstablecimientoItem":
        return cls(
            id=establecimiento.id,
            id_empresa=establecimiento.id_empresa,
            establecimiento=str(establecimiento.establecimiento),
            alias=str(establecimiento.alias),
            direccion=str(establecimiento.direccion),
            activo=establecimiento.activo,
        )


@dataclass(frozen=True)
class ListEstablecimientosOutput:
    items: list[EstablecimientoItem]
    total: int
    page: int
    limit: int = 20
    total_pages: int = 0

    @classmethod
    def from_domain(
        cls,
        establecimientos: list[Establecimiento],
        total: int,
        page: int,
        limit: int,
        total_pages: int,
    ) -> "ListEstablecimientosOutput":
        _ = limit
        return cls(
            items=[EstablecimientoItem.from_domain(x) for x in establecimientos],
            total=total,
            page=page,
            limit=20,
            total_pages=total_pages,
        )
