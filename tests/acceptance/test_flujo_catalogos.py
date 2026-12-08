from __future__ import annotations

import pytest

from src.application.catalogos.dtos.create_catalogos_dto import CreateCatAmbienteInput
from src.application.catalogos.dtos.delete_catalogos_dto import DeleteCatAmbienteInput
from src.application.catalogos.dtos.get_catalogos_dto import GetCatAmbienteInput
from src.application.catalogos.dtos.list_catalogos_dto import ListCatAmbienteInput
from src.application.catalogos.use_cases.create_catalogos import CreateCatalogosUseCase
from src.application.catalogos.use_cases.delete_catalogos import DeleteCatalogosUseCase
from src.application.catalogos.use_cases.get_catalogos import GetCatalogosUseCase
from src.application.catalogos.use_cases.list_catalogos import ListCatalogosUseCase
from tests.helpers.in_memory_catalogos_repo import InMemoryCatalogosStubRepository


@pytest.mark.acceptance
def test_flujo_create_list_get_delete_catalogos() -> None:
    repo = InMemoryCatalogosStubRepository()

    create_uc = CreateCatalogosUseCase(repository=repo)
    list_uc = ListCatalogosUseCase(repository=repo)
    get_uc = GetCatalogosUseCase(repository=repo)
    delete_uc = DeleteCatalogosUseCase(repository=repo)

    created = create_uc.execute(CreateCatAmbienteInput(codigo=2, nombre="PRODUCCION"))
    assert created.is_success is True

    listed = list_uc.execute(ListCatAmbienteInput(page=1, limit=20))
    assert listed.is_success is True
    assert listed.value.total == 1

    got = get_uc.execute(GetCatAmbienteInput(codigo=2))
    assert got.is_success is True
    assert got.value.nombre == "PRODUCCION"

    deleted = delete_uc.execute(DeleteCatAmbienteInput(codigo=2))
    assert deleted.is_success is True
    assert deleted.value.deleted is True

    listed_after = list_uc.execute(ListCatAmbienteInput(page=1, limit=20))
    assert listed_after.is_success is True
    assert listed_after.value.total == 0
