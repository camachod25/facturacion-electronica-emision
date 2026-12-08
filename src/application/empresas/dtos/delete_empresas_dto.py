from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DeleteEmpresaInput:
    id: int | None = None
    ruc: str | None = None

    def __post_init__(self) -> None:
        if self.id is None and self.ruc is None:
            raise ValueError("Debe enviar 'id' o 'ruc'.")
        if self.id is not None and not isinstance(self.id, int):
            raise ValueError("El id debe ser entero.")
        if self.ruc is not None and not isinstance(self.ruc, str):
            raise ValueError("El ruc debe ser texto.")


@dataclass(frozen=True)
class DeleteEmpresaOutput:
    id: int | None
    ruc: str | None
    deleted: bool
    message: str

    @classmethod
    def success_id(cls, id: int) -> "DeleteEmpresaOutput":
        return cls(id=id, ruc=None, deleted=True, message="Empresa eliminada por id.")

    @classmethod
    def success_ruc(cls, ruc: str) -> "DeleteEmpresaOutput":
        return cls(
            id=None,
            ruc=ruc,
            deleted=True,
            message="Empresa eliminada por ruc.",
        )
