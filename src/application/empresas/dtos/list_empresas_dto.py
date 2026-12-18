from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from src.domain.empresas.entities.empresa import Empresa
from src.domain.errors.domain_errors import DomainValidationError


def _validate_positive_integer(value: int | None, nombre: str) -> None:
    if value is None:
        return
    if not isinstance(value, int) or value <= 0:
        raise DomainValidationError(f"{nombre} debe ser un entero positivo.")


def _optional_filters(payload: dict) -> dict:
    return {k: v for k, v in payload.items() if v is not None}


@dataclass(frozen=True)
class ListEmpresasInput:
    page: int = 1
    ruc: str | None = None
    razon_social: str | None = None
    direccion_matriz: str | None = None
    correo: str | None = None
    telefono: str | None = None
    nombre_comercial: str | None = None
    contribuyente_especial: str | None = None
    obligado_contabilidad: str | None = None
    contribuyente_rimpe: str | None = None
    agente_retencion: int | None = None
    gran_contribuyente: str | None = None
    _limit: ClassVar[int] = 20

    def __post_init__(self) -> None:
        _validate_positive_integer(self.page, "page")
        _validate_positive_integer(self.agente_retencion, "agente_retencion")

    def to_filters(self) -> dict[str, object]:
        return _optional_filters(
            {
                "page": self.page,
                "limit": self._limit,
                "ruc": self.ruc,
                "razon_social": self.razon_social,
                "direccion_matriz": self.direccion_matriz,
                "correo": self.correo,
                "telefono": self.telefono,
                "nombre_comercial": self.nombre_comercial,
                "contribuyente_especial": self.contribuyente_especial,
                "obligado_contabilidad": self.obligado_contabilidad,
                "contribuyente_rimpe": self.contribuyente_rimpe,
                "agente_retencion": self.agente_retencion,
                "gran_contribuyente": self.gran_contribuyente,
            }
        )


@dataclass(frozen=True)
class EmpresaItem:
    id: int
    ruc: str
    razon_social: str
    direccion_matriz: str
    firma_elec: str
    logo: str
    telefono: str | None
    correo: str | None
    nombre_comercial: str | None
    contribuyente_especial: str | None
    obligado_contabilidad: str | None
    contribuyente_rimpe: str | None
    agente_retencion: int | None
    gran_contribuyente: str | None
    regimen: str | None
    # Vencimiento del certificado (ISO, AAAA-MM-DD); lo calcula PUT /empresas/<ruc>/firma. None = desconocido.
    firma_vence: str | None = None
    # True si la empresa tiene guardada la clave de la firma (cifrada); la clave nunca se expone.
    firma_clave_guardada: bool = False

    @classmethod
    def from_domain(cls, empresa: Empresa) -> "EmpresaItem":
        return cls(
            id=empresa.id,
            ruc=str(empresa.ruc),
            razon_social=str(empresa.razon_social),
            direccion_matriz=str(empresa.direccion_matriz),
            firma_elec=str(empresa.firma_elec),
            logo=str(empresa.logo),
            telefono=str(empresa.telefono) if empresa.telefono is not None else None,
            correo=str(empresa.correo) if empresa.correo is not None else None,
            nombre_comercial=str(empresa.nombre_comercial)
            if empresa.nombre_comercial is not None
            else None,
            contribuyente_especial=str(empresa.contribuyente_especial)
            if empresa.contribuyente_especial is not None
            else None,
            obligado_contabilidad=str(empresa.obligado_contabilidad)
            if empresa.obligado_contabilidad is not None
            else None,
            contribuyente_rimpe=str(empresa.contribuyente_rimpe)
            if empresa.contribuyente_rimpe is not None
            else None,
            agente_retencion=empresa.agente_retencion.valor
            if empresa.agente_retencion is not None
            else None,
            gran_contribuyente=str(empresa.gran_contribuyente)
            if empresa.gran_contribuyente is not None
            else None,
            regimen=str(empresa.regimen) if empresa.regimen is not None else None,
            firma_vence=empresa.firma_vence.isoformat() if empresa.firma_vence is not None else None,
            firma_clave_guardada=empresa.firma_clave_cifrada is not None,
        )


@dataclass(frozen=True)
class ListEmpresasOutput:
    items: list[EmpresaItem]
    total: int
    page: int
    limit: int = 20
    total_pages: int = 0

    @classmethod
    def from_domain(
        cls,
        empresas: list[Empresa],
        total: int,
        page: int,
        limit: int,
        total_pages: int,
    ) -> "ListEmpresasOutput":
        _ = limit
        return cls(
            items=[EmpresaItem.from_domain(x) for x in empresas],
            total=total,
            page=page,
            limit=20,
            total_pages=total_pages,
        )
