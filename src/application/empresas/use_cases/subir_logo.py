from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass, replace

from src.application.empresas.ports.empresas_repository import EmpresasRepository
from src.application.files.ports.file_storage import FileStorage
from src.application.logs.ports.activity_logger import ActivityLogger
from src.domain.empresas.entities.empresa import Empresa
from src.domain.empresas.value_objects.archivos import LogoEmpresa
from src.domain.errors.domain_errors import DomainError, DomainValidationError, EntityNotFoundError
from src.shared.result import Result

TAMANO_MAXIMO = 524_288
FIRMA_PNG = b"\x89PNG\r\n\x1a\n"
FIRMA_JPEG = b"\xff\xd8\xff"
# Largo maximo del texto base64 que corresponde a TAMANO_MAXIMO bytes (evita decodificar entradas enormes).
_LARGO_B64_MAXIMO = 4 * ((TAMANO_MAXIMO + 2) // 3)


def _extension_y_mime(datos: bytes) -> tuple[str, str]:
    if datos.startswith(FIRMA_PNG):
        return "png", "image/png"
    if datos.startswith(FIRMA_JPEG):
        return "jpg", "image/jpeg"
    raise DomainValidationError("El logo debe ser una imagen PNG o JPEG.")


def _decodificar(contenido: object) -> bytes:
    if not isinstance(contenido, str):
        raise DomainValidationError("contenido debe ser texto en base64.")
    if len(contenido) > _LARGO_B64_MAXIMO:
        raise DomainValidationError("El logo no puede superar los 512 KB.")
    try:
        datos = base64.b64decode(contenido, validate=True)
    except (binascii.Error, ValueError):
        raise DomainValidationError("contenido no es un base64 valido.") from None
    if len(datos) > TAMANO_MAXIMO:
        raise DomainValidationError("El logo no puede superar los 512 KB.")
    return datos


@dataclass
class SubirLogoEmpresaUseCase:
    """Guarda el logo (PNG o JPEG, segun los bytes) de una empresa emisora y apunta `empresa.logo` a el.

    Si algo no valida no se escribe nada en el storage ni se toca la empresa.
    """

    repository: EmpresasRepository
    file_storage: FileStorage
    logger: ActivityLogger

    def execute(self, ruc: str, contenido_b64: object) -> Result[Empresa]:
        try:
            actual = self.repository.obtener(ruc=ruc)
            if actual is None:
                raise EntityNotFoundError("Empresa", ruc)
            datos = _decodificar(contenido_b64)
            extension, mime = _extension_y_mime(datos)
            carpeta = f"/logos/{actual.ruc}/"
            ruta = f"{carpeta}{actual.ruc}.{extension}"
            # Orden: guardar -> upsert -> borrar anterior -> log. Si el upsert falla puede quedar un archivo
            # huerfano (otro formato) o sobrescrito (mismo formato); la siguiente subida a la misma ruta lo repara.
            self.file_storage.save_file(contenido_b64, ruta, mime)
            guardada, _ = self.repository.upsert(replace(actual, logo=LogoEmpresa(ruta)))
        except DomainError as exc:
            return Result.from_exception(exc)
        anterior = str(actual.logo)
        if anterior.startswith(carpeta) and anterior != ruta:
            try:
                self.file_storage.delete_file(anterior)
            except Exception:  # borrado de mejor esfuerzo: el logo nuevo ya quedo guardado
                self.logger.warning(
                    "empresa.logo_archivo_anterior_no_borrado",
                    f"No se pudo borrar el logo anterior de la empresa {guardada.ruc}",
                    modulo="empresas",
                    id_empresa=guardada.id,
                )
        self.logger.info(
            "empresa.logo_actualizado",
            f"Logo de la empresa {guardada.ruc} actualizado",
            modulo="empresas",
            id_empresa=guardada.id,
        )
        return Result.ok(guardada)
