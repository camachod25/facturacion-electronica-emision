from __future__ import annotations

import base64
from dataclasses import dataclass, field
from typing import Any

import pytest
import requests

from src.domain.errors.domain_errors import DomainValidationError, FileNotFoundError
from src.infrastructure.adapters.storage.alfresco_storage import AlfrescoFileStorage, AlfrescoStorageConfig
from src.infrastructure.errors.infrastructure_errors import ExternalServiceError, InfrastructureTimeoutError

BASE = "http://alf:8080/alfresco/api/-default-/public/alfresco/versions/1"
RUC = "1790011674001"


def _b64(datos: bytes) -> str:
    return base64.b64encode(datos).decode()


@dataclass
class Respuesta:
    status_code: int
    cuerpo: Any = None
    content: bytes = b""
    headers: dict = field(default_factory=dict)

    def json(self):
        if self.cuerpo is None:
            raise ValueError("sin json")
        return self.cuerpo


@dataclass
class Llamada:
    method: str
    url: str
    kwargs: dict


class FakeSession:
    """Sesion HTTP falsa: devuelve en orden las respuestas encoladas para (metodo, url)."""

    def __init__(self) -> None:
        self.respuestas: dict[tuple[str, str], list] = {}
        self.llamadas: list[Llamada] = []

    def encolar(self, method: str, url: str, respuesta) -> None:
        self.respuestas.setdefault((method, url), []).append(respuesta)

    def request(self, method: str, url: str, **kwargs):
        self.llamadas.append(Llamada(method, url, kwargs))
        cola = self.respuestas.get((method, url))
        if not cola:
            raise AssertionError(f"llamada inesperada: {method} {url} {kwargs.get('params')}")
        respuesta = cola.pop(0)
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta

    def de(self, method: str) -> list[Llamada]:
        return [c for c in self.llamadas if c.method == method]


@pytest.fixture
def fake() -> FakeSession:
    return FakeSession()


def _storage(fake: FakeSession, url: str = "http://alf:8080") -> AlfrescoFileStorage:
    config = AlfrescoStorageConfig(url=url, user="u", password="secreta", root_node="RAIZ")
    return AlfrescoFileStorage(config, session=fake)


RAIZ = f"{BASE}/nodes/RAIZ"
RAIZ_OK = Respuesta(200, {"entry": {"id": "RAIZ", "isFolder": True}})


@pytest.mark.unit
def test_guardar_nuevo_crea_con_relative_path(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(404))
    fake.encolar("POST", f"{RAIZ}/children", Respuesta(201, {"entry": {"id": "N1"}}))

    _storage(fake).save_file(_b64(b"p12"), f"/firmas/{RUC}/{RUC}.p12", "application/x-pkcs12")

    assert fake.llamadas[0].kwargs["params"] == {"relativePath": f"firmas/{RUC}/{RUC}.p12"}
    post = fake.de("POST")[0]
    assert post.kwargs["data"] == {"name": f"{RUC}.p12", "relativePath": f"firmas/{RUC}", "nodeType": "cm:content",
                                   "versioningEnabled": "false"}
    assert post.kwargs["files"]["filedata"] == (f"{RUC}.p12", b"p12", "application/x-pkcs12")


@pytest.mark.unit
def test_guardar_existente_reemplaza_contenido(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(200, {"entry": {"id": "N1", "isFile": True}}))
    fake.encolar("PUT", f"{BASE}/nodes/N1/content", Respuesta(200, {"entry": {"id": "N1"}}))

    _storage(fake).save_file(_b64(b"<v2/>"), f"/emitidos/{RUC}/facturas/enviadas/c.xml", "application/xml")

    put = fake.de("PUT")[0]
    assert put.kwargs["data"] == b"<v2/>"
    assert put.kwargs["headers"]["Content-Type"] == "application/xml"
    assert fake.de("POST") == []


@pytest.mark.unit
def test_crear_con_conflicto_reintenta_como_reemplazo(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(404))
    fake.encolar("POST", f"{RAIZ}/children", Respuesta(409, {"error": {"briefSummary": "duplicado"}}))
    fake.encolar("GET", RAIZ, Respuesta(200, {"entry": {"id": "N7"}}))
    fake.encolar("PUT", f"{BASE}/nodes/N7/content", Respuesta(200, {"entry": {"id": "N7"}}))

    _storage(fake).save_file(_b64(b"x"), f"/logos/{RUC}/logo.png", "image/png")

    assert fake.de("PUT")[0].url == f"{BASE}/nodes/N7/content"


@pytest.mark.unit
def test_guardar_en_la_raiz_no_envia_relative_path(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(404))
    fake.encolar("POST", f"{RAIZ}/children", Respuesta(201, {"entry": {"id": "N1"}}))

    _storage(fake).save_file(_b64(b"x"), "/a.xml", "application/xml")

    assert "relativePath" not in fake.de("POST")[0].kwargs["data"]


@pytest.mark.unit
def test_descarga_devuelve_file(fake) -> None:
    ruta = f"/emitidos/{RUC}/facturas/autorizadas/c_aut.xml"
    fake.encolar("GET", RAIZ, Respuesta(200, {"entry": {"id": "N1", "name": "c_aut.xml",
                                                        "content": {"mimeType": "application/xml"}}}))
    fake.encolar("GET", f"{BASE}/nodes/N1/content", Respuesta(200, content=b"<xml/>"))

    archivo = _storage(fake).download_file(ruta)

    assert archivo.ruta == ruta
    assert archivo.nombre == "c_aut.xml" and archivo.mime_type == "application/xml"
    assert base64.b64decode(archivo.b64) == b"<xml/>"


@pytest.mark.unit
def test_descarga_inexistente_devuelve_none(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(404))
    fake.encolar("GET", RAIZ, RAIZ_OK)
    assert _storage(fake).download_file("/x/a.xml") is None


@pytest.mark.unit
def test_descarga_con_error_del_servidor_lanza(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(500, {"error": {"briefSummary": "caido", "logId": "L1"}}))

    with pytest.raises(ExternalServiceError) as e:
        _storage(fake).download_file("/x/a.xml")

    assert "500" in str(e.value) and "caido" in str(e.value)
    assert e.value.details["logId"] == "L1"


@pytest.mark.unit
def test_timeout_lanza_infrastructure_timeout(fake) -> None:
    fake.encolar("GET", RAIZ, requests.Timeout("lento"))
    with pytest.raises(InfrastructureTimeoutError):
        _storage(fake).download_file("/x/a.xml")


@pytest.mark.unit
def test_sin_conexion_lanza_external_service_error(fake) -> None:
    fake.encolar("GET", RAIZ, requests.ConnectionError("refused"))
    with pytest.raises(ExternalServiceError):
        _storage(fake).exists("/x/a.xml")


@pytest.mark.unit
def test_exists(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(200, {"entry": {"id": "N1"}}))
    fake.encolar("GET", RAIZ, Respuesta(404))
    fake.encolar("GET", RAIZ, RAIZ_OK)
    storage = _storage(fake)

    assert storage.exists("/x/a.xml") is True
    assert storage.exists("/x/b.xml") is False
    assert storage.exists("") is False
    assert len(fake.llamadas) == 3


@pytest.mark.unit
def test_borrar_existente(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(200, {"entry": {"id": "N1"}}))
    fake.encolar("DELETE", f"{BASE}/nodes/N1", Respuesta(204))

    _storage(fake).delete_file("/x/a.xml")

    assert fake.de("DELETE")[0].kwargs["params"] == {"permanent": "true"}


@pytest.mark.unit
def test_borrar_inexistente_lanza_file_not_found(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(404))
    fake.encolar("GET", RAIZ, RAIZ_OK)
    with pytest.raises(FileNotFoundError):
        _storage(fake).delete_file("/x/a.xml")


@pytest.mark.unit
def test_error_401_no_expone_la_clave(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(401, {"error": {"briefSummary": "Authentication failed"}}))

    with pytest.raises(ExternalServiceError) as e:
        _storage(fake).download_file("/x/a.xml")

    assert "401" in str(e.value)
    assert "secreta" not in str(e.value) and "secreta" not in repr(e.value.details)


@pytest.mark.unit
def test_rutas_invalidas_se_rechazan(fake) -> None:
    storage = _storage(fake)
    for ruta in ["", "   ", "/../x.xml", "/firmas/../../x", "/a/./../b"]:
        with pytest.raises(DomainValidationError):
            storage.save_file(_b64(b"x"), ruta, "text/plain")
    assert fake.llamadas == []


@pytest.mark.unit
def test_url_con_barra_final(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(404))
    fake.encolar("GET", RAIZ, RAIZ_OK)
    assert _storage(fake, url="http://alf:8080/").exists("/x/a.xml") is False


@pytest.mark.unit
def test_raiz_inexistente_lanza_en_vez_de_archivo_inexistente(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(404))  # busqueda del archivo
    fake.encolar("GET", RAIZ, Respuesta(404, {"error": {"briefSummary": "nodo RAIZ no existe"}}))  # la raiz

    with pytest.raises(ExternalServiceError) as e:
        _storage(fake).download_file("/firmas/1/1.p12")

    assert "ALFRESCO_ROOT_NODE" in str(e.value)
    assert "relativePath" not in fake.llamadas[1].kwargs.get("params", {})


@pytest.mark.unit
def test_raiz_se_comprueba_una_sola_vez(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(404))
    fake.encolar("GET", RAIZ, Respuesta(200, {"entry": {"id": "RAIZ", "isFolder": True}}))
    fake.encolar("GET", RAIZ, Respuesta(404))
    storage = _storage(fake)

    assert storage.download_file("/x/a.xml") is None
    assert storage.download_file("/x/b.xml") is None
    assert len(fake.llamadas) == 3


@pytest.mark.unit
def test_crear_sin_versiones(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(404))
    fake.encolar("POST", f"{RAIZ}/children", Respuesta(201, {"entry": {"id": "N1"}}))

    _storage(fake).save_file(_b64(b"x"), f"/firmas/{RUC}/{RUC}.p12", "application/x-pkcs12")

    assert fake.de("POST")[0].kwargs["data"]["versioningEnabled"] == "false"


@pytest.mark.unit
def test_conflicto_de_carpeta_reintenta_la_creacion(fake) -> None:
    fake.encolar("GET", RAIZ, Respuesta(404))
    fake.encolar("POST", f"{RAIZ}/children", Respuesta(409, {"error": {"briefSummary": "carpeta duplicada"}}))
    fake.encolar("GET", RAIZ, Respuesta(404))
    fake.encolar("POST", f"{RAIZ}/children", Respuesta(201, {"entry": {"id": "N2"}}))

    _storage(fake).save_file(_b64(b"x"), f"/emitidos/{RUC}/facturas/enviadas/c.xml", "application/xml")

    assert len(fake.de("POST")) == 2


@pytest.mark.unit
def test_la_config_no_muestra_la_clave() -> None:
    config = AlfrescoStorageConfig(url="http://alf:8080", user="u", password="secreta", root_node="RAIZ")
    assert "secreta" not in repr(config)
