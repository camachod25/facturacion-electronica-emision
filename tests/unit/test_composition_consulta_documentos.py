from __future__ import annotations

import pytest

from src.composition.config import get_config
from src.composition.container import Container
from src.infrastructure.persistence.in_memory.in_memory_emision_repository import (
    InMemoryConsultaDocumentosEmitidos,
)


@pytest.mark.unit
def test_el_container_en_memoria_consulta_los_repositorios_de_los_seis_tipos(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PERSISTENCE", "in_memory")
    get_config.cache_clear()
    try:
        container = Container.build()
    finally:
        get_config.cache_clear()

    consulta = container.consulta_documentos_emitidos
    assert isinstance(consulta, InMemoryConsultaDocumentosEmitidos)
    assert len({id(r) for r in consulta.repositorios}) == 6
    assert consulta.hay_documentos(1, "001") is False
