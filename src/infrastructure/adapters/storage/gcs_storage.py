from __future__ import annotations

import base64
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Optional

from src.application.files.ports.file_storage import FileStorage
from src.domain.errors.domain_errors import DomainValidationError, FileNotFoundError
from src.domain.files.entities.file import File

try:
    from google.cloud import storage
except Exception:  # pragma: no cover
    storage = None


@dataclass(frozen=True)
class GCSStorageConfig:
    bucket_name: str
    credentials_path: str | None = None


class GCSFileStorage(FileStorage):
    """Adaptador de almacenamiento en Google Cloud Storage."""

    def __init__(self, config: GCSStorageConfig) -> None:
        if storage is None:
            raise RuntimeError(
                "google-cloud-storage no está instalado. Instálalo para usar GCSFileStorage."
            )
        if not config.bucket_name or not config.bucket_name.strip():
            raise DomainValidationError("FILE_STORAGE_BUCKET es obligatorio para GCS.")

        self._config = config
        self._client = self._build_client()
        self._bucket = self._client.bucket(self._config.bucket_name.strip())

    def _build_client(self):
        if self._config.credentials_path:
            return storage.Client.from_service_account_json(self._config.credentials_path)
        return storage.Client()

    def save_file(
        self,
        b64: str,
        ruta: str,
        mime_type: str,
    ) -> None:
        payload = File.from_ruta_y_b64(ruta=ruta, b64=b64, mime_type=mime_type)
        blob = self._bucket.blob(payload.ruta)
        # upload_from_string sobrescribe si el objeto ya existe.
        blob.upload_from_string(payload.contenido_bytes(), content_type=payload.mime_type)

    def download_file(self, ruta: str) -> Optional[File]:
        if not isinstance(ruta, str) or not ruta.strip():
            raise DomainValidationError("La ruta del archivo es obligatoria.")

        blob = self._bucket.blob(ruta)
        if not blob.exists():
            return None

        content = blob.download_as_bytes()
        b64 = base64.b64encode(content).decode("ascii")
        mime_type = blob.content_type or "application/octet-stream"
        nombre = PurePosixPath(ruta).name

        return File(
            ruta=ruta,
            nombre=nombre,
            mime_type=mime_type,
            b64=b64,
        )

    def exists(self, ruta: str) -> bool:
        if not isinstance(ruta, str) or not ruta.strip():
            return False
        return self._bucket.blob(ruta).exists()

    def delete_file(self, ruta: str) -> None:
        if not isinstance(ruta, str) or not ruta.strip():
            raise DomainValidationError("La ruta del archivo es obligatoria.")

        blob = self._bucket.blob(ruta)
        if not blob.exists():
            raise FileNotFoundError(ruta)
        blob.delete()
