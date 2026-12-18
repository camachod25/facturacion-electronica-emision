from __future__ import annotations

import base64
import mimetypes
from pathlib import Path, PurePosixPath
from typing import Optional

from src.application.files.ports.file_storage import FileStorage
from src.domain.errors.domain_errors import DomainValidationError, FileNotFoundError
from src.domain.files.entities.file import File


class LocalFileStorage(FileStorage):
    """Guarda los archivos (XML, firmas, logos, RIDE) en una carpeta del disco.

    Las rutas del sistema (`/firmas/<ruc>/<ruc>.p12`, ...) se resuelven dentro de `base_dir`; una ruta que intente
    salir de esa carpeta (`..`) se rechaza. El tipo MIME se deduce de la extension.
    """

    def __init__(self, base_dir: str | Path) -> None:
        if not str(base_dir).strip():
            raise DomainValidationError("FILE_STORAGE_PATH es obligatorio para el storage local.")
        self._base = Path(base_dir).resolve()
        self._base.mkdir(parents=True, exist_ok=True)

    def _resolver(self, ruta: str) -> Path:
        if not isinstance(ruta, str) or not ruta.strip():
            raise DomainValidationError("La ruta del archivo es obligatoria.")
        destino = (self._base / ruta.strip().lstrip("/")).resolve()
        if destino != self._base and self._base not in destino.parents:
            raise DomainValidationError("La ruta del archivo no es valida.")
        return destino

    def save_file(self, b64: str, ruta: str, mime_type: str) -> None:
        payload = File.from_ruta_y_b64(ruta=ruta, b64=b64, mime_type=mime_type)
        destino = self._resolver(payload.ruta)
        destino.parent.mkdir(parents=True, exist_ok=True)
        temporal = destino.with_name(destino.name + ".tmp")
        temporal.write_bytes(payload.contenido_bytes())
        temporal.replace(destino)  # escritura atomica: nadie lee un archivo a medias

    def download_file(self, ruta: str) -> Optional[File]:
        origen = self._resolver(ruta)
        if not origen.is_file():
            return None
        return File(
            ruta=ruta,
            nombre=PurePosixPath(ruta).name,
            mime_type=mimetypes.guess_type(origen.name)[0] or "application/octet-stream",
            b64=base64.b64encode(origen.read_bytes()).decode("ascii"),
        )

    def exists(self, ruta: str) -> bool:
        if not isinstance(ruta, str) or not ruta.strip():
            return False
        return self._resolver(ruta).is_file()

    def delete_file(self, ruta: str) -> None:
        origen = self._resolver(ruta)
        if not origen.is_file():
            raise FileNotFoundError(ruta)
        origen.unlink()
