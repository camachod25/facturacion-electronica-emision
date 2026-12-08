from __future__ import annotations

from dataclasses import dataclass

from src.domain.establecimientos.entities.establecimiento import Establecimiento
from src.domain.establecimientos.value_objects.alias import AliasEstablecimiento
from src.domain.establecimientos.value_objects.codigo import CodigoEstablecimiento
from src.domain.establecimientos.value_objects.direccion import DireccionEstablecimiento


def _coerce_int(value: int | str, nombre: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValueError(f"El campo {nombre} debe ser un entero.")


@dataclass(frozen=True)
class UpsertEstablecimientoInput:
    id: int | None
    id_empresa: int | str
    establecimiento: str
    alias: str
    direccion: str
    activo: bool = True

    def to_domain(self) -> Establecimiento:
        return Establecimiento(
            id=self.id,
            id_empresa=_coerce_int(self.id_empresa, "id_empresa"),
            establecimiento=CodigoEstablecimiento(self.establecimiento),
            alias=AliasEstablecimiento(self.alias),
            direccion=DireccionEstablecimiento(self.direccion),
            activo=self.activo,
        )


@dataclass(frozen=True)
class UpsertEstablecimientoOutput:
    id: int | None
    id_empresa: int
    establecimiento: str
    alias: str
    direccion: str
    activo: bool
    upserted: bool

    @classmethod
    def from_domain(
        cls,
        establecimiento: Establecimiento,
        upserted: bool,
    ) -> "UpsertEstablecimientoOutput":
        return cls(
            id=establecimiento.id,
            id_empresa=establecimiento.id_empresa,
            establecimiento=str(establecimiento.establecimiento),
            alias=str(establecimiento.alias),
            direccion=str(establecimiento.direccion),
            activo=establecimiento.activo,
            upserted=upserted,
        )
