from __future__ import annotations

import pytest

from src.composition.config import get_config
from src.composition.container import _build_file_storage
from src.domain.errors.domain_errors import DomainValidationError
from src.infrastructure.adapters.storage.alfresco_storage import AlfrescoFileStorage, AlfrescoStorageConfig

_ALFRESCO = ("ALFRESCO_URL", "ALFRESCO_USER", "ALFRESCO_PASSWORD", "ALFRESCO_ROOT_NODE", "ALFRESCO_TIMEOUT")


@pytest.fixture
def entorno(monkeypatch: pytest.MonkeyPatch, tmp_path):
    """Entorno limpio: sin el .env del repo ni variables ALFRESCO_* del sistema."""
    monkeypatch.chdir(tmp_path)
    for nombre in _ALFRESCO:
        monkeypatch.delenv(nombre, raising=False)
    get_config.cache_clear()
    yield monkeypatch
    get_config.cache_clear()


@pytest.mark.unit
def test_alfresco_completo_construye_el_adaptador(entorno) -> None:
    for nombre, valor in {"FILE_STORAGE": "alfresco", "ALFRESCO_URL": "http://alf:8080", "ALFRESCO_USER": "u",
                          "ALFRESCO_PASSWORD": "p", "ALFRESCO_ROOT_NODE": "RAIZ", "ALFRESCO_TIMEOUT": "15"}.items():
        entorno.setenv(nombre, valor)

    storage = _build_file_storage("alfresco")

    assert isinstance(storage, AlfrescoFileStorage)
    assert storage.config == AlfrescoStorageConfig("http://alf:8080", "u", "p", "RAIZ", 15.0)


@pytest.mark.unit
def test_alfresco_sin_variables_nombra_las_que_faltan(entorno) -> None:
    entorno.setenv("FILE_STORAGE", "alfresco")
    entorno.setenv("ALFRESCO_URL", "http://alf:8080")
    entorno.setenv("ALFRESCO_USER", "   ")

    with pytest.raises(DomainValidationError) as e:
        _build_file_storage("alfresco")

    for nombre in ("ALFRESCO_USER", "ALFRESCO_PASSWORD", "ALFRESCO_ROOT_NODE"):
        assert nombre in str(e.value)
    assert "ALFRESCO_URL" not in str(e.value)


@pytest.mark.unit
def test_storage_desconocido_menciona_alfresco(entorno) -> None:
    with pytest.raises(ValueError, match="alfresco"):
        _build_file_storage("s3")
