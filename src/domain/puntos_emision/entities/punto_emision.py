from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError
from src.domain.puntos_emision.value_objects.ambiente import AmbientePuntoEmision
from src.domain.puntos_emision.value_objects.codigo import CodigoPuntoEmision
from src.domain.puntos_emision.value_objects.info_adicional import InfoAdicionalPuntoEmision
from src.domain.puntos_emision.value_objects.secuenciales import SecuencialPuntoEmision


TIPOS_SECUENCIAL = ("factura", "nota_deb", "nota_cred", "comp_ret", "liq_com", "guia_rem")
SECUENCIAL_MAXIMO = 999_999_999


@dataclass(frozen=True)
class PuntoEmision:
    id: int | None
    id_establecimiento: int
    punto_emision: CodigoPuntoEmision
    factura: SecuencialPuntoEmision
    nota_deb: SecuencialPuntoEmision
    nota_cred: SecuencialPuntoEmision
    comp_ret: SecuencialPuntoEmision
    liq_com: SecuencialPuntoEmision
    guia_rem: SecuencialPuntoEmision
    activo: bool
    ambiente: AmbientePuntoEmision
    info_adicional: InfoAdicionalPuntoEmision | None = None

    def __post_init__(self) -> None:
        if self.id is not None and (not isinstance(self.id, int) or self.id <= 0):
            raise DomainValidationError("id debe ser entero mayor a cero o None.")
        if not isinstance(self.id_establecimiento, int) or self.id_establecimiento <= 0:
            raise DomainValidationError("id_establecimiento debe ser entero mayor a cero.")
        if not isinstance(self.punto_emision, CodigoPuntoEmision):
            raise DomainValidationError("punto_emision debe ser de tipo CodigoPuntoEmision.")
        if not isinstance(self.factura, SecuencialPuntoEmision):
            raise DomainValidationError("factura debe ser de tipo SecuencialPuntoEmision.")
        if not isinstance(self.nota_deb, SecuencialPuntoEmision):
            raise DomainValidationError("nota_deb debe ser de tipo SecuencialPuntoEmision.")
        if not isinstance(self.nota_cred, SecuencialPuntoEmision):
            raise DomainValidationError("nota_cred debe ser de tipo SecuencialPuntoEmision.")
        if not isinstance(self.comp_ret, SecuencialPuntoEmision):
            raise DomainValidationError("comp_ret debe ser de tipo SecuencialPuntoEmision.")
        if not isinstance(self.liq_com, SecuencialPuntoEmision):
            raise DomainValidationError("liq_com debe ser de tipo SecuencialPuntoEmision.")
        if not isinstance(self.guia_rem, SecuencialPuntoEmision):
            raise DomainValidationError("guia_rem debe ser de tipo SecuencialPuntoEmision.")
        if not isinstance(self.activo, bool):
            raise DomainValidationError("activo debe ser booleano.")
        if not isinstance(self.ambiente, AmbientePuntoEmision):
            raise DomainValidationError("ambiente debe ser de tipo AmbientePuntoEmision.")
        if self.info_adicional is not None and not isinstance(
            self.info_adicional, InfoAdicionalPuntoEmision
        ):
            raise DomainValidationError(
                "info_adicional debe ser de tipo InfoAdicionalPuntoEmision o None."
            )
