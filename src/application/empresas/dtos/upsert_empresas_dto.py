from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from src.domain.empresas.entities.empresa import Empresa
from src.domain.empresas.value_objects.archivos import FirmaElectronicaEmpresa, LogoEmpresa
from src.domain.empresas.value_objects.correo import CorreoEmpresa
from src.domain.empresas.value_objects.direccion_matriz import DireccionMatrizEmpresa
from src.domain.empresas.value_objects.identificadores import (
    AgenteRetencionEmpresa,
    ContribuyenteEspecialEmpresa,
)
from src.domain.empresas.value_objects.nombre_comercial import NombreComercialEmpresa
from src.domain.empresas.value_objects.razon_social import RazonSocialEmpresa
from src.domain.empresas.value_objects.regimen import (
    ContribuyenteRimpeEmpresa,
    GranContribuyenteEmpresa,
    ObligadoContabilidadEmpresa,
)
from src.domain.empresas.value_objects.regimen_texto import RegimenEmpresa
from src.domain.empresas.value_objects.ruc import Ruc
from src.domain.empresas.value_objects.telefono import TelefonoEmpresa


def _strip_or_none(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _coerce_int(value: int | str, nombre: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValueError(f"El campo {nombre} debe ser un entero.")


# Campos de UpsertEmpresaInput que calcula el sistema (firma_vence sale de PUT /empresas/<ruc>/firma):
# ninguna ruta con JSON del cliente los acepta.
CAMPOS_CALCULADOS = frozenset({"firma_vence"})


@dataclass(frozen=True)
class UpsertEmpresaInput:
    id: int | None
    ruc: str
    razon_social: str
    direccion_matriz: str
    firma_elec: str
    logo: str
    telefono: str | None = None
    correo: str | None = None
    nombre_comercial: str | None = None
    contribuyente_especial: str | None = None
    obligado_contabilidad: str | None = None
    contribuyente_rimpe: str | None = None
    agente_retencion: int | str | None = None
    gran_contribuyente: str | None = None
    regimen: str | None = None
    # Lo calcula la subida de la firma (PUT /empresas/<ruc>/firma); NULL = vencimiento desconocido.
    firma_vence: date | None = None

    def to_domain(self) -> Empresa:
        telefono = _strip_or_none(self.telefono)
        correo = _strip_or_none(self.correo)
        nombre_comercial = _strip_or_none(self.nombre_comercial)
        contribuyente_especial = _strip_or_none(self.contribuyente_especial)
        obligado_contabilidad = _strip_or_none(self.obligado_contabilidad)
        contribuyente_rimpe = _strip_or_none(self.contribuyente_rimpe)
        gran_contribuyente = _strip_or_none(self.gran_contribuyente)
        regimen = _strip_or_none(self.regimen)

        return Empresa(
            id=self.id,
            ruc=Ruc(self.ruc),
            razon_social=RazonSocialEmpresa(self.razon_social),
            direccion_matriz=DireccionMatrizEmpresa(self.direccion_matriz),
            firma_elec=FirmaElectronicaEmpresa(self.firma_elec),
            logo=LogoEmpresa(self.logo),
            telefono=TelefonoEmpresa(telefono) if telefono else None,
            correo=CorreoEmpresa(correo) if correo else None,
            nombre_comercial=NombreComercialEmpresa(nombre_comercial)
            if nombre_comercial
            else None,
            contribuyente_especial=ContribuyenteEspecialEmpresa(contribuyente_especial)
            if contribuyente_especial
            else None,
            obligado_contabilidad=ObligadoContabilidadEmpresa(obligado_contabilidad)
            if obligado_contabilidad
            else None,
            contribuyente_rimpe=ContribuyenteRimpeEmpresa(contribuyente_rimpe)
            if contribuyente_rimpe
            else None,
            agente_retencion=AgenteRetencionEmpresa(
                _coerce_int(self.agente_retencion, "agente_retencion")
            )
            if self.agente_retencion is not None
            else None,
            gran_contribuyente=GranContribuyenteEmpresa(gran_contribuyente)
            if gran_contribuyente
            else None,
            regimen=RegimenEmpresa(regimen) if regimen else None,
            firma_vence=self.firma_vence,
        )


@dataclass(frozen=True)
class UpsertEmpresaOutput:
    id: int | None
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
    upserted: bool
    # Vencimiento del certificado (ISO); lo calcula PUT /empresas/<ruc>/firma. El upsert general lo deja en None
    # (el .p12 pudo cambiar por fuera con la misma ruta).
    firma_vence: str | None = None
    # True si la empresa tiene guardada la clave de la firma (cifrada); la clave nunca se expone.
    firma_clave_guardada: bool = False

    @classmethod
    def from_domain(cls, empresa: Empresa, upserted: bool) -> "UpsertEmpresaOutput":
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
            upserted=upserted,
        )
