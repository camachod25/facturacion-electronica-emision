from __future__ import annotations

from dataclasses import dataclass

from src.application.empresas.ports.empresas_repository import EmpresasRepository
from src.application.logs import context
from src.domain.empresas.entities.empresa import Empresa
from src.domain.errors.domain_errors import DomainValidationError, EntityNotFoundError


@dataclass
class EmpresaResolver:
    """Resuelve la empresa emisora por su RUC."""

    empresas_repository: EmpresasRepository

    def resolver_empresa(self, ruc: str) -> Empresa:
        if not ruc:
            raise DomainValidationError("ruc es obligatorio")
        empresa = self.empresas_repository.obtener(ruc=ruc)
        if empresa is None:
            raise EntityNotFoundError("Empresa", ruc)
        context.set_id_empresa(empresa.id)
        return empresa
