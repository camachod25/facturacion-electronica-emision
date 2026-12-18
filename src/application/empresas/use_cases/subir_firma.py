from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Callable

from src.application.empresas.firma import MENSAJE_VENCIDA, validar_firma
from src.application.empresas.ports.cifrador_claves import MENSAJE_SIN_LLAVE, CifradorClaves, CifradorDeshabilitado
from src.application.empresas.ports.empresas_repository import EmpresasRepository
from src.application.files.ports.file_storage import FileStorage
from src.application.logs.ports.activity_logger import ActivityLogger
from src.domain.empresas.entities.empresa import Empresa
from src.domain.empresas.value_objects.archivos import FirmaElectronicaEmpresa
from src.domain.errors.domain_errors import DomainError, DomainValidationError, EntityNotFoundError
from src.shared.result import Result

TAMANO_MAXIMO = 262_144
# Largo maximo del texto base64 que corresponde a TAMANO_MAXIMO bytes (evita decodificar entradas enormes).
_LARGO_B64_MAXIMO = 4 * ((TAMANO_MAXIMO + 2) // 3)
_MENSAJE_TAMANO = "La firma no puede superar los 256 KB"


def utcnow() -> datetime:
    """Hora actual en UTC sin tzinfo (misma convencion que el vencimiento de `validar_firma`)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _decodificar(contenido: object) -> bytes:
    if not isinstance(contenido, str):
        raise DomainValidationError("contenido debe ser texto en base64.")
    if len(contenido) > _LARGO_B64_MAXIMO:
        raise DomainValidationError(_MENSAJE_TAMANO)
    try:
        datos = base64.b64decode(contenido, validate=True)
    except (binascii.Error, ValueError):
        raise DomainValidationError("contenido no es un base64 valido.") from None
    if len(datos) > TAMANO_MAXIMO:
        raise DomainValidationError(_MENSAJE_TAMANO)
    return datos


@dataclass
class SubirFirmaEmpresaUseCase:
    """Guarda la firma electronica (.p12) de una empresa emisora, validada con su clave, y su fecha de vencimiento.

    Con `guardar_clave=True` la clave se guarda cifrada (FIRMA_CLAVE_KEY) para emitir sin enviarla; sin el, se borra
    la que hubiera, porque puede no abrir el .p12 nuevo. La clave nunca se registra en logs. Si algo no valida no se
    escribe nada en el storage ni se toca la empresa.
    """

    repository: EmpresasRepository
    file_storage: FileStorage
    logger: ActivityLogger
    reloj: Callable[[], datetime] = utcnow
    cifrador: CifradorClaves = field(default_factory=CifradorDeshabilitado)

    def execute(
        self, ruc: str, contenido_b64: object, clave: object, guardar_clave: object = False
    ) -> Result[Empresa]:
        try:
            # `is` y no isinstance: 1/0 no cuentan como booleanos.
            if guardar_clave is not True and guardar_clave is not False:
                raise DomainValidationError("guardar_clave debe ser true o false.")
            actual = self.repository.obtener(ruc=ruc)
            if actual is None:
                raise EntityNotFoundError("Empresa", ruc)
            if guardar_clave and not self.cifrador.habilitado:
                raise DomainValidationError(MENSAJE_SIN_LLAVE)
            datos = _decodificar(contenido_b64)
            vence = validar_firma(datos, clave)
            if vence < self.reloj():
                raise DomainValidationError(MENSAJE_VENCIDA)
            cifrada = self.cifrador.cifrar(clave) if guardar_clave else None
            # Primero se borra la clave guardada: si algo falla despues, la empresa queda sin clave (pide clave_firma)
            # y nunca con la clave vieja junto al .p12 nuevo.
            self.repository.guardar_clave_firma(actual.id, None)
            ruta = f"/firmas/{actual.ruc}/{actual.ruc}.p12"
            self.file_storage.save_file(contenido_b64, ruta, "application/x-pkcs12")
            guardada, _ = self.repository.upsert(
                replace(actual, firma_elec=FirmaElectronicaEmpresa(ruta), firma_vence=vence.date())
            )
            self.repository.guardar_clave_firma(guardada.id, cifrada)
            guardada = replace(guardada, firma_clave_cifrada=cifrada)
        except DomainError as exc:
            return Result.from_exception(exc)
        self.logger.info(
            "empresa.firma_actualizada",
            f"Firma electronica de la empresa {guardada.ruc} actualizada",
            modulo="empresas",
            id_empresa=guardada.id,
            contexto={"vence": vence.date().isoformat(), "clave_guardada": cifrada is not None},
        )
        return Result.ok(guardada)
