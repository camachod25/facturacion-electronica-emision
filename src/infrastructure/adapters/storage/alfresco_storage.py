from __future__ import annotations

import base64
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any, Optional

import requests

from src.application.files.ports.file_storage import FileStorage
from src.domain.errors.domain_errors import DomainValidationError, FileNotFoundError
from src.domain.files.entities.file import File
from src.infrastructure.errors.infrastructure_errors import ExternalServiceError, InfrastructureTimeoutError

_API = "/alfresco/api/-default-/public/alfresco/versions/1"


@dataclass(frozen=True)
class AlfrescoStorageConfig:
    url: str
    user: str
    password: str = field(repr=False)
    root_node: str
    timeout: float = 60.0


class AlfrescoFileStorage(FileStorage):
    """Guarda los archivos (XML, firmas, logos, RIDE) en Alfresco por su API REST v1.

    La ruta del sistema (`/firmas/<ruc>/<ruc>.p12`, ...) se usa como ruta relativa bajo la carpeta `root_node`; las
    carpetas intermedias que falten se crean al subir. Guardar un archivo que ya existe reemplaza su contenido. Un
    fallo de Alfresco (credenciales, permisos, servidor, red) lanza un error con su codigo HTTP: nunca se confunde con
    "archivo inexistente".
    """

    def __init__(self, config: AlfrescoStorageConfig, session: requests.Session | None = None) -> None:
        self.config = config
        self._base = config.url.rstrip("/") + _API
        if session is None:
            session = requests.Session()
            session.auth = (config.user, config.password)
        self._session = session
        self._raiz_verificada = False

    # ------------------------------------------------------------------ puerto

    def save_file(self, b64: str, ruta: str, mime_type: str) -> None:
        rel = self._relativa(ruta)
        payload = File.from_ruta_y_b64(ruta=ruta, b64=b64, mime_type=mime_type)
        contenido = payload.contenido_bytes()
        nodo = self._buscar(rel, ruta)
        if nodo is not None:
            self._reemplazar(nodo["id"], contenido, mime_type, ruta)
            return
        if self._crear(rel, contenido, mime_type, ruta):
            return
        # 409: otro proceso creo el archivo, o una carpeta intermedia, entre la busqueda y la subida
        nodo = self._buscar(rel, ruta)
        if nodo is None:
            if self._crear(rel, contenido, mime_type, ruta):  # era la carpeta: ya existe, se reintenta
                return
            nodo = self._buscar(rel, ruta)
        if nodo is None:
            raise ExternalServiceError(
                "Alfresco respondio 409 al crear el archivo, pero no se encuentra",
                details={"status": 409, "operacion": "crear", "ruta": ruta},
            )
        self._reemplazar(nodo["id"], contenido, mime_type, ruta)

    def download_file(self, ruta: str) -> Optional[File]:
        nodo = self._buscar(self._relativa(ruta), ruta, verificar_raiz=True)
        if nodo is None:
            return None
        respuesta = self._llamar("GET", f"/nodes/{nodo['id']}/content", (200,), "descargar", ruta)
        mime = ((nodo.get("content") or {}).get("mimeType")
                or (respuesta.headers or {}).get("Content-Type")
                or "application/octet-stream")
        return File(
            ruta=ruta,
            nombre=PurePosixPath(ruta).name,
            mime_type=mime,
            b64=base64.b64encode(respuesta.content).decode("ascii"),
        )

    def delete_file(self, ruta: str) -> None:
        nodo = self._buscar(self._relativa(ruta), ruta, verificar_raiz=True)
        if nodo is None:
            raise FileNotFoundError(ruta)
        self._llamar("DELETE", f"/nodes/{nodo['id']}", (200, 204), "borrar", ruta, params={"permanent": "true"})

    def exists(self, ruta: str) -> bool:
        if not isinstance(ruta, str) or not ruta.strip():
            return False
        return self._buscar(self._relativa(ruta), ruta, verificar_raiz=True) is not None

    # ------------------------------------------------------------------ apoyo

    @staticmethod
    def _relativa(ruta: str) -> str:
        if not isinstance(ruta, str) or not ruta.strip():
            raise DomainValidationError("La ruta del archivo es obligatoria.")
        rel = ruta.strip().lstrip("/")
        partes = rel.split("/")
        if not rel or any(p == ".." for p in partes):
            raise DomainValidationError("La ruta del archivo no es valida.")
        return "/".join(p for p in partes if p not in ("", "."))

    def _buscar(self, rel: str, ruta: str, verificar_raiz: bool = False) -> dict | None:
        """Nodo de la ruta, o None si no existe.

        Con `verificar_raiz`, un 404 se confirma una vez comprobando la carpeta raiz: si la que falta es la raiz
        (ALFRESCO_ROOT_NODE mal configurado o borrado), se lanza error en vez de informar "archivo inexistente".
        """
        respuesta = self._llamar("GET", f"/nodes/{self.config.root_node}", (200, 404), "buscar", ruta,
                                 params={"relativePath": rel})
        if respuesta.status_code == 404:
            if verificar_raiz and not self._raiz_verificada:
                self._verificar_raiz(ruta)
            return None
        return respuesta.json()["entry"]

    def _verificar_raiz(self, ruta: str) -> None:
        respuesta = self._llamar("GET", f"/nodes/{self.config.root_node}", (200, 404), "verificar raiz", ruta)
        if respuesta.status_code == 404:
            resumen, log_id = _error_alfresco(respuesta)
            raise ExternalServiceError(
                f"La carpeta raiz ALFRESCO_ROOT_NODE no existe en Alfresco: {resumen}",
                details={"status": 404, "logId": log_id, "operacion": "verificar raiz", "ruta": ruta},
            )
        self._raiz_verificada = True

    def _crear(self, rel: str, contenido: bytes, mime: str, ruta: str) -> bool:
        """Sube un archivo nuevo; False si Alfresco responde 409 (ya existe)."""
        carpeta = str(PurePosixPath(rel).parent)
        nombre = PurePosixPath(rel).name
        # Sin versiones: un reemplazo no deja en el historial el contenido anterior (p. ej. una firma .p12 vieja)
        data = {"name": nombre, "nodeType": "cm:content", "versioningEnabled": "false"}
        if carpeta not in ("", "."):
            data["relativePath"] = carpeta
        respuesta = self._llamar("POST", f"/nodes/{self.config.root_node}/children", (201, 409), "crear", ruta,
                                 files={"filedata": (nombre, contenido, mime)}, data=data)
        return respuesta.status_code == 201

    def _reemplazar(self, node_id: str, contenido: bytes, mime: str, ruta: str) -> None:
        self._llamar("PUT", f"/nodes/{node_id}/content", (200,), "reemplazar", ruta,
                     data=contenido, headers={"Content-Type": mime})

    def _llamar(self, method: str, path: str, ok: tuple[int, ...], operacion: str, ruta: str, **kwargs: Any):
        detalles: dict[str, Any] = {"operacion": operacion, "ruta": ruta}
        try:
            respuesta = self._session.request(method, self._base + path, timeout=self.config.timeout, **kwargs)
        except requests.Timeout as exc:
            raise InfrastructureTimeoutError(
                f"Alfresco no respondio a tiempo ({operacion} {ruta})", details=detalles
            ) from exc
        except requests.RequestException as exc:
            raise ExternalServiceError(
                f"No se pudo conectar con Alfresco ({operacion} {ruta}): {type(exc).__name__}", details=detalles
            ) from exc
        if respuesta.status_code in ok:
            return respuesta
        resumen, log_id = _error_alfresco(respuesta)
        detalles.update(status=respuesta.status_code, logId=log_id)
        raise ExternalServiceError(
            f"Alfresco respondio {respuesta.status_code} ({operacion} {ruta}): {resumen}", details=detalles
        )


def _error_alfresco(respuesta) -> tuple[str, str | None]:
    try:
        error = respuesta.json().get("error") or {}
    except ValueError:
        return "sin detalle", None
    return str(error.get("briefSummary") or "sin detalle"), error.get("logId")
