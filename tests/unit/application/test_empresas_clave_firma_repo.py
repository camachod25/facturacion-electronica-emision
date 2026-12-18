"""Clave de la firma cifrada guardada en la empresa (repositorio en memoria y DTOs)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.application.empresas.dtos.get_empresas_dto import GetEmpresaOutput
from src.application.empresas.dtos.list_empresas_dto import EmpresaItem
from src.application.empresas.dtos.upsert_empresas_dto import UpsertEmpresaInput
from src.domain.empresas.entities.empresa import Empresa
from src.domain.empresas.value_objects.telefono import TelefonoEmpresa
from src.domain.errors.domain_errors import DomainValidationError, EntityNotFoundError
from src.infrastructure.persistence.in_memory.in_memory_repository import InMemoryEmpresasRepository

TOKEN = "gAAAA-token"


@pytest.fixture
def repo() -> InMemoryEmpresasRepository:
    return InMemoryEmpresasRepository()


@pytest.fixture
def empresa(repo) -> Empresa:
    dto = UpsertEmpresaInput(
        id=None, ruc="1790011674001", razon_social="Empresa Uno SA", direccion_matriz="Av. 1",
        firma_elec="/firmas/x.p12", logo="no-logo.png",
    )
    guardada, _ = repo.upsert(dto.to_domain())
    return guardada


@pytest.mark.unit
class TestRepositorioEnMemoria:
    def test_guardar_y_leer_clave_cifrada(self, repo, empresa) -> None:
        repo.guardar_clave_firma(empresa.id, TOKEN)
        assert repo.obtener(ruc=str(empresa.ruc)).firma_clave_cifrada == TOKEN

    def test_upsert_general_no_borra_la_clave(self, repo, empresa) -> None:
        repo.guardar_clave_firma(empresa.id, TOKEN)
        guardada, _ = repo.upsert(replace(empresa, firma_clave_cifrada=None, telefono=TelefonoEmpresa("022999999")))
        assert guardada.firma_clave_cifrada == TOKEN
        assert repo.obtener(ruc=str(empresa.ruc)).firma_clave_cifrada == TOKEN
        assert str(repo.obtener(ruc=str(empresa.ruc)).telefono) == "022999999"

    def test_upsert_general_por_ruc_sin_id_no_borra_la_clave(self, repo, empresa) -> None:
        repo.guardar_clave_firma(empresa.id, TOKEN)
        repo.upsert(replace(empresa, id=None, firma_clave_cifrada=None))
        assert repo.obtener(ruc=str(empresa.ruc)).firma_clave_cifrada == TOKEN

    def test_upsert_de_empresa_nueva_no_trae_clave(self, repo) -> None:
        nueva = UpsertEmpresaInput(
            id=None, ruc="0990011674001", razon_social="Dos", direccion_matriz="Av. 2",
            firma_elec="/f.p12", logo="no-logo.png",
        ).to_domain()
        guardada, _ = repo.upsert(replace(nueva, firma_clave_cifrada=TOKEN))
        assert guardada.firma_clave_cifrada is None

    def test_guardar_none_borra(self, repo, empresa) -> None:
        repo.guardar_clave_firma(empresa.id, TOKEN)
        repo.guardar_clave_firma(empresa.id, None)
        assert repo.obtener(ruc=str(empresa.ruc)).firma_clave_cifrada is None

    def test_empresa_inexistente(self, repo) -> None:
        with pytest.raises(EntityNotFoundError):
            repo.guardar_clave_firma(9999, TOKEN)


@pytest.mark.unit
class TestEntidadYDtos:
    def test_entidad_rechaza_clave_cifrada_vacia(self, empresa) -> None:
        with pytest.raises(DomainValidationError):
            replace(empresa, firma_clave_cifrada="")

    def test_get_expone_solo_la_bandera(self, empresa) -> None:
        out = GetEmpresaOutput.from_domain(replace(empresa, firma_clave_cifrada=TOKEN))
        assert out.firma_clave_guardada is True
        assert TOKEN not in repr(out.__dict__)
        assert GetEmpresaOutput.from_domain(empresa).firma_clave_guardada is False

    def test_listado_expone_solo_la_bandera(self, empresa) -> None:
        out = EmpresaItem.from_domain(replace(empresa, firma_clave_cifrada=TOKEN))
        assert out.firma_clave_guardada is True
        assert TOKEN not in repr(out.__dict__)
