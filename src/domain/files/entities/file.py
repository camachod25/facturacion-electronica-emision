from __future__ import annotations

import base64
from dataclasses import dataclass
from pathlib import PurePosixPath

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class File:
    ruta: str
    nombre: str
    mime_type: str
    b64: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.ruta, str) or not self.ruta.strip():
            raise DomainValidationError("La ruta del archivo es obligatoria.")
        if not isinstance(self.nombre, str) or not self.nombre.strip():
            raise DomainValidationError("El nombre del archivo es obligatorio.")
        if not isinstance(self.mime_type, str) or not self.mime_type.strip():
            raise DomainValidationError("El mime_type del archivo es obligatorio.")
        
        if self.b64 is not None:
            if not isinstance(self.b64, str) or not self.b64.strip():
                raise DomainValidationError("El contenido b64 del archivo no puede estar vacio.")
            try:
                base64.b64decode(self.b64, validate=True)
            except Exception as exc:
                raise DomainValidationError("El contenido b64 del archivo no es válido.") from exc

    @classmethod
    def from_ruta_y_b64(cls, ruta: str, b64: str, mime_type: str) -> "File":
        nombre = PurePosixPath(ruta).name
        if not nombre:
            raise DomainValidationError("No se pudo inferir el nombre del archivo desde la ruta.")
        return cls(ruta=ruta, nombre=nombre, mime_type=mime_type, b64=b64)

    def contenido_bytes(self) -> bytes:
        if self.b64 is None:
            raise DomainValidationError("El archivo no tiene contenido b64 cargado.")
        return base64.b64decode(self.b64)

    def contenido_texto(self, encoding: str = "utf-8") -> str:
        return self.contenido_bytes().decode(encoding)
