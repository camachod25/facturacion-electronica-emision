from __future__ import annotations

from dataclasses import dataclass

from src.domain.empresas.entities.empresa import Empresa


@dataclass(frozen=True)
class GetEmpresaInput:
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
class GetEmpresaOutput:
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
    def from_domain(cls, empresa: Empresa) -> "GetEmpresaOutput":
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
