from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DeleteEstablecimientoInput:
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
class DeleteEstablecimientoOutput:
    id: int | None
    id_empresa: int | None
    establecimiento: str | None
    deleted: bool
    message: str

    @classmethod
    def success_id(cls, id: int) -> "DeleteEstablecimientoOutput":
        return cls(
            id=id,
            id_empresa=None,
            establecimiento=None,
            deleted=True,
            message="Establecimiento eliminado por id.",
        )

    @classmethod
    def success_natural_key(
        cls,
        id_empresa: int,
        establecimiento: str,
    ) -> "DeleteEstablecimientoOutput":
        return cls(
            id=None,
            id_empresa=id_empresa,
            establecimiento=establecimiento,
            deleted=True,
            message="Establecimiento eliminado por id_empresa y establecimiento.",
        )
