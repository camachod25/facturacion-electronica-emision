from __future__ import annotations

import pytest

from src.application.catalogos.dtos.create_catalogos_dto import (
    CreateCatAmbienteInput,
    CreateCatTipoComprobanteInput,
)
from src.application.catalogos.dtos.delete_catalogos_dto import DeleteCatAmbienteInput
from src.application.catalogos.dtos.get_catalogos_dto import GetCatAmbienteInput
from src.application.catalogos.dtos.list_catalogos_dto import ListCatAmbienteInput
from src.application.catalogos.use_cases.create_catalogos import CreateCatalogosUseCase
from src.application.catalogos.use_cases.delete_catalogos import DeleteCatalogosUseCase
from src.application.catalogos.use_cases.get_catalogos import GetCatalogosUseCase
from src.application.catalogos.use_cases.list_catalogos import ListCatalogosUseCase
from tests.helpers.in_memory_catalogos_repo import InMemoryCatalogosStubRepository


@pytest.mark.unit
def test_create_and_get_catalogo_ambiente() -> None:
    repo = InMemoryCatalogosStubRepository()
    create_uc = CreateCatalogosUseCase(repository=repo)
    get_uc = GetCatalogosUseCase(repository=repo)

    create_result = create_uc.execute(CreateCatAmbienteInput(codigo=2, nombre="PRODUCCION"))
    assert create_result.is_success is True
    assert create_result.value.codigo == 2

    get_result = get_uc.execute(GetCatAmbienteInput(codigo=2))
    assert get_result.is_success is True
    assert get_result.value.nombre == "PRODUCCION"


@pytest.mark.unit
def test_list_catalogos_con_filtros_opcionales() -> None:
    repo = InMemoryCatalogosStubRepository()
    create_uc = CreateCatalogosUseCase(repository=repo)
    list_uc = ListCatalogosUseCase(repository=repo)

    create_uc.execute(CreateCatAmbienteInput(codigo=1, nombre="PRUEBAS"))
    create_uc.execute(CreateCatAmbienteInput(codigo=2, nombre="PRODUCCION"))

    list_result = list_uc.execute(ListCatAmbienteInput(page=1, limit=20, codigo=2))
    assert list_result.is_success is True
    assert list_result.value.total == 1
    assert list_result.value.items[0].codigo == 2


@pytest.mark.unit
def test_delete_catalogo_no_existente_retorna_error() -> None:
    repo = InMemoryCatalogosStubRepository()
    delete_uc = DeleteCatalogosUseCase(repository=repo)

    result = delete_uc.execute(DeleteCatAmbienteInput(codigo=999))

    assert result.is_failure is True
    assert result.error.layer == "domain"
    assert result.error.code == "ENTITY_NOT_FOUND"


@pytest.mark.unit
def test_create_catalogo_tipo_comprobante_upsert() -> None:
    repo = InMemoryCatalogosStubRepository()
    create_uc = CreateCatalogosUseCase(repository=repo)

    first = create_uc.execute(
        CreateCatTipoComprobanteInput(codigo="01", nombre="Factura", cod_portal_sri=1)
    )
    second = create_uc.execute(
        CreateCatTipoComprobanteInput(codigo="01", nombre="Factura Actualizada", cod_portal_sri=10)
    )

    assert first.is_success is True
    assert second.is_success is True
    assert second.value.nombre == "Factura Actualizada"
    assert second.value.cod_portal_sri == 10
