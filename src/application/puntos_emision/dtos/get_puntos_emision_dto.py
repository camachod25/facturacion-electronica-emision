from __future__ import annotations

from dataclasses import dataclass

from src.domain.puntos_emision.entities.punto_emision import PuntoEmision


@dataclass(frozen=True)
class GetPuntoEmisionInput:
    id: int | None = None
    id_establecimiento: int | None = None
    punto_emision: str | None = None

    def __post_init__(self) -> None:
        if self.id is None and (self.id_establecimiento is None or self.punto_emision is None):
            raise ValueError("Debe enviar 'id' o el par 'id_establecimiento' y 'punto_emision'.")
        if self.id is not None and not isinstance(self.id, int):
            raise ValueError("El id debe ser entero.")
        if self.id_establecimiento is not None and not isinstance(self.id_establecimiento, int):
            raise ValueError("El id_establecimiento debe ser entero.")
        if self.punto_emision is not None and not isinstance(self.punto_emision, str):
            raise ValueError("El punto_emision debe ser texto.")


@dataclass(frozen=True)
class GetPuntoEmisionOutput:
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
    def from_domain(cls, punto_emision: PuntoEmision) -> "GetPuntoEmisionOutput":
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
