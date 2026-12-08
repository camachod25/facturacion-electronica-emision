from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from src.domain.errors.domain_errors import DomainValidationError
from src.domain.puntos_emision.entities.punto_emision import PuntoEmision


def _validate_positive_integer(value: int | None, nombre: str) -> None:
    if value is None:
        return
    if not isinstance(value, int) or value <= 0:
        raise DomainValidationError(f"{nombre} debe ser un entero positivo.")


def _validate_optional_bool(value: bool | None, nombre: str) -> None:
    if value is None:
        return
    if not isinstance(value, bool):
        raise DomainValidationError(f"{nombre} debe ser booleano.")


def _optional_filters(payload: dict) -> dict:
    return {k: v for k, v in payload.items() if v is not None}


@dataclass(frozen=True)
class ListPuntosEmisionInput:
    page: int = 1
    id_establecimiento: int | None = None
    punto_emision: str | None = None
    activo: bool | None = None
    ambiente: int | None = None
    info_adicional: str | None = None
    _limit: ClassVar[int] = 20

    def __post_init__(self) -> None:
        _validate_positive_integer(self.page, "page")
        _validate_positive_integer(self.id_establecimiento, "id_establecimiento")
        _validate_positive_integer(self.ambiente, "ambiente")
        _validate_optional_bool(self.activo, "activo")

    def to_filters(self) -> dict[str, object]:
        return _optional_filters(
            {
                "page": self.page,
                "limit": self._limit,
                "id_establecimiento": self.id_establecimiento,
                "punto_emision": self.punto_emision,
                "activo": self.activo,
                "ambiente": self.ambiente,
                "info_adicional": self.info_adicional,
            }
        )


@dataclass(frozen=True)
class PuntoEmisionItem:
    id: int
    id_establecimiento: int
    punto_emision: str
    factura: int
    nota_deb: int
    nota_cred: int
    comp_ret: int
    liq_com: int
    guia_rem: int
    activo: bool
    ambiente: int
    info_adicional: str | None

    @classmethod
    def from_domain(cls, punto_emision: PuntoEmision) -> "PuntoEmisionItem":
        return cls(
            id=punto_emision.id,
            id_establecimiento=punto_emision.id_establecimiento,
            punto_emision=str(punto_emision.punto_emision),
            factura=punto_emision.factura.valor,
            nota_deb=punto_emision.nota_deb.valor,
            nota_cred=punto_emision.nota_cred.valor,
            comp_ret=punto_emision.comp_ret.valor,
            liq_com=punto_emision.liq_com.valor,
            guia_rem=punto_emision.guia_rem.valor,
            activo=punto_emision.activo,
            ambiente=punto_emision.ambiente.valor,
            info_adicional=str(punto_emision.info_adicional)
            if punto_emision.info_adicional is not None
            else None,
        )


@dataclass(frozen=True)
class ListPuntosEmisionOutput:
    items: list[PuntoEmisionItem]
    total: int
    page: int
    limit: int = 20
    total_pages: int = 0

    @classmethod
    def from_domain(
        cls,
        puntos_emision: list[PuntoEmision],
        total: int,
        page: int,
        limit: int,
        total_pages: int,
    ) -> "ListPuntosEmisionOutput":
        _ = limit
        return cls(
            items=[PuntoEmisionItem.from_domain(x) for x in puntos_emision],
            total=total,
            page=page,
            limit=20,
            total_pages=total_pages,
        )
