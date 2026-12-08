from __future__ import annotations

from dataclasses import dataclass

from src.domain.errors.domain_errors import DomainValidationError
from src.domain.puntos_emision.entities.punto_emision import SECUENCIAL_MAXIMO, PuntoEmision
from src.domain.puntos_emision.value_objects.ambiente import AmbientePuntoEmision
from src.domain.puntos_emision.value_objects.codigo import CodigoPuntoEmision
from src.domain.puntos_emision.value_objects.info_adicional import InfoAdicionalPuntoEmision
from src.domain.puntos_emision.value_objects.secuenciales import SecuencialPuntoEmision


def _coerce_int(value: int | str, nombre: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValueError(f"El campo {nombre} debe ser un entero.")





def _secuencial(value: int | str, nombre: str) -> SecuencialPuntoEmision:
    numero = _coerce_int(value, nombre)
    if not 0 <= numero <= SECUENCIAL_MAXIMO:
        raise DomainValidationError(f"El secuencial de {nombre} debe estar entre 0 y {SECUENCIAL_MAXIMO}.")
    return SecuencialPuntoEmision(numero)


def _strip_or_none(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


@dataclass(frozen=True)
class UpsertPuntoEmisionInput:
    id: int | None
    id_establecimiento: int | str
    punto_emision: str
    factura: int | str
    nota_deb: int | str
    nota_cred: int | str
    comp_ret: int | str
    liq_com: int | str
    guia_rem: int | str
    activo: bool
    ambiente: int | str
    info_adicional: str | None = None

    def to_domain(self) -> PuntoEmision:
        info_adicional = _strip_or_none(self.info_adicional)
        return PuntoEmision(
            id=self.id,
            id_establecimiento=_coerce_int(self.id_establecimiento, "id_establecimiento"),
            punto_emision=CodigoPuntoEmision(self.punto_emision),
            factura=_secuencial(self.factura, "factura"),
            nota_deb=_secuencial(self.nota_deb, "nota_deb"),
            nota_cred=_secuencial(self.nota_cred, "nota_cred"),
            comp_ret=_secuencial(self.comp_ret, "comp_ret"),
            liq_com=_secuencial(self.liq_com, "liq_com"),
            guia_rem=_secuencial(self.guia_rem, "guia_rem"),
            activo=self.activo,
            ambiente=AmbientePuntoEmision(_coerce_int(self.ambiente, "ambiente")),
            info_adicional=InfoAdicionalPuntoEmision(info_adicional) if info_adicional else None,
        )


@dataclass(frozen=True)
class UpsertPuntoEmisionOutput:
    id: int | None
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
    upserted: bool

    @classmethod
    def from_domain(
        cls,
        punto_emision: PuntoEmision,
        upserted: bool,
    ) -> "UpsertPuntoEmisionOutput":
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
            upserted=upserted,
        )
