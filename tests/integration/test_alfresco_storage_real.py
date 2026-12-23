"""Ciclo completo del storage contra un Alfresco real.

Se ejecuta solo con ALFRESCO_URL, ALFRESCO_USER, ALFRESCO_PASSWORD y ALFRESCO_ROOT_NODE en el entorno; crea una
carpeta pruebas-api/<uuid> bajo la raiz y la borra al terminar.
"""
from __future__ import annotations

import base64
import os
import uuid

import pytest

from src.infrastructure.adapters.storage.alfresco_storage import AlfrescoFileStorage, AlfrescoStorageConfig

_VARIABLES = ("ALFRESCO_URL", "ALFRESCO_USER", "ALFRESCO_PASSWORD", "ALFRESCO_ROOT_NODE")

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not all(os.getenv(v) for v in _VARIABLES), reason="sin variables ALFRESCO_*"),
]


def _b64(datos: bytes) -> str:
    return base64.b64encode(datos).decode()


def test_ciclo_completo_contra_alfresco() -> None:
    storage = AlfrescoFileStorage(AlfrescoStorageConfig(
        url=os.environ["ALFRESCO_URL"],
        user=os.environ["ALFRESCO_USER"],
        password=os.environ["ALFRESCO_PASSWORD"],
        root_node=os.environ["ALFRESCO_ROOT_NODE"],
    ))
    carpeta = f"pruebas-api/{uuid.uuid4()}"
    ruta = f"/{carpeta}/sub/a.xml"
    try:
        storage.save_file(_b64(b"<v1/>"), ruta, "application/xml")  # crea las carpetas intermedias
        storage.save_file(_b64(b"<v2/>"), ruta, "application/xml")  # reemplaza el contenido

        assert base64.b64decode(storage.download_file(ruta).b64) == b"<v2/>"
        assert storage.exists(ruta)

        storage.delete_file(ruta)
        assert storage.download_file(ruta) is None
    finally:
        nodo = storage._buscar(carpeta, carpeta)
        if nodo is not None:
            storage._llamar("DELETE", f"/nodes/{nodo['id']}", (200, 204), "limpiar", carpeta,
                            params={"permanent": "true"})
