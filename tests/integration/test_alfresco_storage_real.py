"""Ciclo completo del storage contra un Alfresco real.

Se ejecuta solo con ALFRESCO_URL, ALFRESCO_USER, ALFRESCO_PASSWORD y ALFRESCO_TEST_ROOT_NODE en el entorno. Usa
ALFRESCO_TEST_ROOT_NODE (una carpeta de pruebas) y nunca ALFRESCO_ROOT_NODE, para no escribir en la carpeta real
aunque el .env de produccion este cargado. Crea pruebas-api/<uuid> bajo esa carpeta y la borra al terminar.
"""
from __future__ import annotations

import base64
import os
import uuid

import pytest

from src.infrastructure.adapters.storage.alfresco_storage import AlfrescoFileStorage, AlfrescoStorageConfig

_VARIABLES = ("ALFRESCO_URL", "ALFRESCO_USER", "ALFRESCO_PASSWORD", "ALFRESCO_TEST_ROOT_NODE")

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not all(os.getenv(v) for v in _VARIABLES), reason="sin ALFRESCO_URL/USER/PASSWORD y ALFRESCO_TEST_ROOT_NODE"),
]


def _b64(datos: bytes) -> str:
    return base64.b64encode(datos).decode()


def test_ciclo_completo_contra_alfresco() -> None:
    storage = AlfrescoFileStorage(AlfrescoStorageConfig(
        url=os.environ["ALFRESCO_URL"],
        user=os.environ["ALFRESCO_USER"],
        password=os.environ["ALFRESCO_PASSWORD"],
        root_node=os.environ["ALFRESCO_TEST_ROOT_NODE"],
    ))
    carpeta = f"pruebas-api/{uuid.uuid4()}"
    ruta = f"/{carpeta}/sub/a.xml"
    try:
        storage.save_file(_b64(b"<v1/>"), ruta, "application/xml")  # crea las carpetas intermedias
        storage.save_file(_b64(b"<v2/>"), ruta, "application/xml")  # reemplaza el contenido

        assert base64.b64decode(storage.download_file(ruta).b64) == b"<v2/>"
        # versioningEnabled=false: el reemplazo no deja la version anterior en el historial
        nodo = storage._buscar(ruta.lstrip("/"), ruta)
        versiones = storage._llamar("GET", f"/nodes/{nodo['id']}/versions", (200, 404), "versiones", ruta)
        if versiones.status_code == 200:
            assert len(versiones.json()["list"]["entries"]) <= 1
        assert storage.exists(ruta)

        storage.delete_file(ruta)
        assert storage.download_file(ruta) is None
    finally:
        nodo = storage._buscar(carpeta, carpeta)
        if nodo is not None:
            storage._llamar("DELETE", f"/nodes/{nodo['id']}", (200, 204), "limpiar", carpeta,
                            params={"permanent": "true"})
