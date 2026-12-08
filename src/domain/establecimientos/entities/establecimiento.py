from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError
from src.domain.establecimientos.value_objects.alias import AliasEstablecimiento
from src.domain.establecimientos.value_objects.codigo import CodigoEstablecimiento
from src.domain.establecimientos.value_objects.direccion import DireccionEstablecimiento


@dataclass(frozen=True)
class Establecimiento:
    id: int | None
    id_empresa: int
    establecimiento: CodigoEstablecimiento
    alias: AliasEstablecimiento
    direccion: DireccionEstablecimiento
    activo: bool = True

    def __post_init__(self) -> None:
        if self.id is not None and (not isinstance(self.id, int) or self.id <= 0):
            raise DomainValidationError("id debe ser entero mayor a cero o None.")
        if not isinstance(self.id_empresa, int) or self.id_empresa <= 0:
            raise DomainValidationError("id_empresa debe ser entero mayor a cero.")
        if not isinstance(self.establecimiento, CodigoEstablecimiento):
            raise DomainValidationError("establecimiento debe ser de tipo CodigoEstablecimiento.")
        if not isinstance(self.alias, AliasEstablecimiento):
            raise DomainValidationError("alias debe ser de tipo AliasEstablecimiento.")
        if not isinstance(self.direccion, DireccionEstablecimiento):
            raise DomainValidationError("direccion debe ser de tipo DireccionEstablecimiento.")
        if not isinstance(self.activo, bool):
            raise DomainValidationError("activo debe ser booleano.")
