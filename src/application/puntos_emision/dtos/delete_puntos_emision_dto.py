from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DeletePuntoEmisionInput:
    id: int | None = None
    id_establecimiento: int | None = None
    punto_emision: str | None = None
    ambiente: int | None = None

    def __post_init__(self) -> None:
        if self.id is None and (self.id_establecimiento is None or self.punto_emision is None):
            raise ValueError("Debe enviar 'id' o el par 'id_establecimiento' y 'punto_emision'.")
        if self.ambiente is not None and not isinstance(self.ambiente, int):
            raise ValueError("El ambiente debe ser entero.")
        if self.id is not None and not isinstance(self.id, int):
            raise ValueError("El id debe ser entero.")
        if self.id_establecimiento is not None and not isinstance(self.id_establecimiento, int):
            raise ValueError("El id_establecimiento debe ser entero.")
        if self.punto_emision is not None and not isinstance(self.punto_emision, str):
            raise ValueError("El punto_emision debe ser texto.")


@dataclass(frozen=True)
class DeletePuntoEmisionOutput:
    id: int | None
    id_establecimiento: int | None
    punto_emision: str | None
    deleted: bool
    message: str

    @classmethod
    def success_id(cls, id: int) -> "DeletePuntoEmisionOutput":
        return cls(
            id=id,
            id_establecimiento=None,
            punto_emision=None,
            deleted=True,
            message="Punto de emision eliminado por id.",
        )

    @classmethod
    def success_natural_key(
        cls,
        id_establecimiento: int,
        punto_emision: str,
    ) -> "DeletePuntoEmisionOutput":
        return cls(
            id=None,
            id_establecimiento=id_establecimiento,
            punto_emision=punto_emision,
            deleted=True,
            message="Punto de emision eliminado por id_establecimiento y punto_emision.",
        )
