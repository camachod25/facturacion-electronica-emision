from __future__ import annotations

from dataclasses import dataclass

from src.domain.establecimientos.entities.establecimiento import Establecimiento


@dataclass(frozen=True)
class GetEstablecimientoInput:
    id: int | None = None
    id_empresa: int | None = None
    establecimiento: str | None = None

    def __post_init__(self) -> None:
        if self.id is None and (self.id_empresa is None or self.establecimiento is None):
            raise ValueError("Debe enviar 'id' o el par 'id_empresa' y 'establecimiento'.")
        if self.id is not None and not isinstance(self.id, int):
            raise ValueError("El id debe ser entero.")
        if self.id_empresa is not None and not isinstance(self.id_empresa, int):
            raise ValueError("El id_empresa debe ser entero.")
        if self.establecimiento is not None and not isinstance(self.establecimiento, str):
            raise ValueError("El establecimiento debe ser texto.")


@dataclass(frozen=True)
class GetEstablecimientoOutput:
    id: int
    id_empresa: int
    establecimiento: str
    alias: str
    direccion: str
    activo: bool

    @classmethod
    def from_domain(cls, establecimiento: Establecimiento) -> "GetEstablecimientoOutput":
        return cls(
            id=establecimiento.id,
            id_empresa=establecimiento.id_empresa,
            establecimiento=str(establecimiento.establecimiento),
            alias=str(establecimiento.alias),
            direccion=str(establecimiento.direccion),
            activo=establecimiento.activo,
        )
