from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

from src.domain.empresas.value_objects.archivos import FirmaElectronicaEmpresa, LogoEmpresa
from src.domain.empresas.value_objects.correo import CorreoEmpresa
from src.domain.empresas.value_objects.direccion_matriz import DireccionMatrizEmpresa
from src.domain.empresas.value_objects.identificadores import (
    AgenteRetencionEmpresa,
    ContribuyenteEspecialEmpresa,
)
from src.domain.empresas.value_objects.nombre_comercial import NombreComercialEmpresa
from src.domain.empresas.value_objects.ruc import Ruc
from src.domain.empresas.value_objects.regimen_texto import RegimenEmpresa
from src.domain.empresas.value_objects.razon_social import RazonSocialEmpresa
from src.domain.empresas.value_objects.regimen import (
    ContribuyenteRimpeEmpresa,
    GranContribuyenteEmpresa,
    ObligadoContabilidadEmpresa,
)
from src.domain.empresas.value_objects.telefono import TelefonoEmpresa
from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class Empresa:
    id: int | None
    ruc: Ruc
    razon_social: RazonSocialEmpresa
    direccion_matriz: DireccionMatrizEmpresa
    firma_elec: FirmaElectronicaEmpresa
    logo: LogoEmpresa
    telefono: TelefonoEmpresa | None = None
    correo: CorreoEmpresa | None = None
    nombre_comercial: NombreComercialEmpresa | None = None
    contribuyente_especial: ContribuyenteEspecialEmpresa | None = None
    obligado_contabilidad: ObligadoContabilidadEmpresa | None = None
    contribuyente_rimpe: ContribuyenteRimpeEmpresa | None = None
    agente_retencion: AgenteRetencionEmpresa | None = None
    gran_contribuyente: GranContribuyenteEmpresa | None = None
    regimen: RegimenEmpresa | None = None
    firma_vence: date | None = None
    # Clave del .p12 cifrada (texto opaco para el dominio). Solo la escribe EmpresasRepository.guardar_clave_firma.
    # repr=False: que un log o un traceback de la entidad no muestre el texto cifrado.
    firma_clave_cifrada: str | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.id is not None and (not isinstance(self.id, int) or self.id <= 0):
            raise DomainValidationError("id debe ser entero mayor a cero o None.")
        if not isinstance(self.ruc, Ruc):
            raise DomainValidationError("ruc debe ser de tipo RucEmpresa.")
        if not isinstance(self.razon_social, RazonSocialEmpresa):
            raise DomainValidationError("razon_social debe ser de tipo RazonSocialEmpresa.")
        if not isinstance(self.direccion_matriz, DireccionMatrizEmpresa):
            raise DomainValidationError("direccion_matriz debe ser de tipo DireccionMatrizEmpresa.")
        if not isinstance(self.firma_elec, FirmaElectronicaEmpresa):
            raise DomainValidationError("firma_elec debe ser de tipo FirmaElectronicaEmpresa.")
        if not isinstance(self.logo, LogoEmpresa):
            raise DomainValidationError("logo debe ser de tipo LogoEmpresa.")
        if self.telefono is not None and not isinstance(self.telefono, TelefonoEmpresa):
            raise DomainValidationError("telefono debe ser de tipo TelefonoEmpresa o None.")
        if self.correo is not None and not isinstance(self.correo, CorreoEmpresa):
            raise DomainValidationError("correo debe ser de tipo CorreoEmpresa o None.")
        if self.nombre_comercial is not None and not isinstance(
            self.nombre_comercial, NombreComercialEmpresa
        ):
            raise DomainValidationError(
                "nombre_comercial debe ser de tipo NombreComercialEmpresa o None."
            )
        if self.contribuyente_especial is not None and not isinstance(
            self.contribuyente_especial, ContribuyenteEspecialEmpresa
        ):
            raise DomainValidationError(
                "contribuyente_especial debe ser de tipo ContribuyenteEspecialEmpresa o None."
            )
        if self.obligado_contabilidad is not None and not isinstance(
            self.obligado_contabilidad, ObligadoContabilidadEmpresa
        ):
            raise DomainValidationError(
                "obligado_contabilidad debe ser de tipo ObligadoContabilidadEmpresa o None."
            )
        if self.contribuyente_rimpe is not None and not isinstance(
            self.contribuyente_rimpe, ContribuyenteRimpeEmpresa
        ):
            raise DomainValidationError(
                "contribuyente_rimpe debe ser de tipo ContribuyenteRimpeEmpresa o None."
            )
        if self.agente_retencion is not None and not isinstance(
            self.agente_retencion, AgenteRetencionEmpresa
        ):
            raise DomainValidationError(
                "agente_retencion debe ser de tipo AgenteRetencionEmpresa o None."
            )
        if self.gran_contribuyente is not None and not isinstance(
            self.gran_contribuyente, GranContribuyenteEmpresa
        ):
            raise DomainValidationError(
                "gran_contribuyente debe ser de tipo GranContribuyenteEmpresa o None."
            )
        if self.regimen is not None and not isinstance(self.regimen, RegimenEmpresa):
            raise DomainValidationError("regimen debe ser de tipo RegimenEmpresa o None.")
        if self.firma_vence is not None and (
            not isinstance(self.firma_vence, date) or isinstance(self.firma_vence, datetime)
        ):
            raise DomainValidationError("firma_vence debe ser una fecha o None.")
        if self.firma_clave_cifrada is not None and (
            not isinstance(self.firma_clave_cifrada, str) or not self.firma_clave_cifrada
        ):
            raise DomainValidationError("firma_clave_cifrada debe ser texto no vacio o None.")
