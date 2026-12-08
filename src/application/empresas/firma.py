from __future__ import annotations

import base64
import binascii
from datetime import datetime

from cryptography.hazmat.primitives.serialization import pkcs12

from src.application.files.ports.file_storage import FileStorage
from src.domain.empresas.entities.empresa import Empresa
from src.domain.errors.domain_errors import DomainValidationError

MENSAJE_INVALIDA = "El archivo de firma no es válido"
MENSAJE_CLAVE = "La clave no abre el archivo de firma"
MENSAJE_VENCIDA = "La firma está vencida"
MENSAJE_SIN_FIRMA = "La empresa no tiene un archivo de firma cargado"


def validar_firma(datos: bytes, clave: object) -> datetime:
    """Abre el .p12 con la clave y devuelve el vencimiento (UTC, sin tzinfo) de su certificado.

    Ningun mensaje de error incluye la clave, el contenido ni el texto de la excepcion original.
    """
    if not isinstance(clave, str) or not clave:
        raise DomainValidationError("clave debe ser texto no vacio.")
    try:
        _, certificado, _ = pkcs12.load_key_and_certificates(datos, clave.encode("utf-8"))
    except Exception as exc:
        # cryptography usa ValueError tanto para clave incorrecta como para archivo invalido; se distingue por el texto
        # ("Invalid password or PKCS12 data" cubre ambos): se prueba sin clave para separar un archivo corrupto.
        if "password" in str(exc).lower() and _es_pkcs12(datos):
            raise DomainValidationError(MENSAJE_CLAVE) from None
        raise DomainValidationError(MENSAJE_INVALIDA) from None
    if certificado is None:
        raise DomainValidationError(MENSAJE_INVALIDA)
    return certificado.not_valid_after_utc.replace(tzinfo=None)


def _es_pkcs12(datos: bytes) -> bool:
    """True si los bytes parecen un PKCS#12 (estructura DER SEQUENCE) aunque la clave no lo abra."""
    try:
        pkcs12.load_pkcs12(datos, None)
    except Exception as exc:
        return "password" in str(exc).lower() or "mac" in str(exc).lower()
    return True


def abrir_firma_de_empresa(file_storage: FileStorage, empresa: Empresa, clave: object, ahora: datetime) -> None:
    """Comprueba que la empresa tiene firma, que la clave la abre y que no esta vencida. No devuelve ni guarda nada."""
    ruta = str(empresa.firma_elec).strip()
    archivo = file_storage.download_file(ruta) if ruta else None
    if archivo is None or not archivo.b64:
        raise DomainValidationError(MENSAJE_SIN_FIRMA)
    try:
        datos = base64.b64decode(archivo.b64, validate=True)
    except (binascii.Error, ValueError):
        raise DomainValidationError(MENSAJE_INVALIDA) from None
    if validar_firma(datos, clave) < ahora:
        raise DomainValidationError(MENSAJE_VENCIDA)
