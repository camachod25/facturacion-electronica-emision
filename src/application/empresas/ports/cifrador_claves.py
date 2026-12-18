from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.errors.domain_errors import DomainValidationError

MENSAJE_SIN_LLAVE = "No está configurada FIRMA_CLAVE_KEY: no se puede guardar la clave de la firma"
MENSAJE_SIN_LLAVE_PARA_USAR = "No está configurada FIRMA_CLAVE_KEY: no se puede usar la clave guardada de la firma"
MENSAJE_NO_DESCIFRA = "La clave guardada de la firma no se puede descifrar; vuelva a subir la firma"


class ClaveNoDescifrableError(DomainValidationError):
    """La clave guardada no se puede descifrar con las llaves configuradas. Nunca lleva detalles del token."""

    def __init__(self) -> None:
        super().__init__(MENSAJE_NO_DESCIFRA)


class CifradorClaves(ABC):
    """Puerto de salida para cifrar la clave de la firma electronica que se guarda en la base."""

    @property
    @abstractmethod
    def habilitado(self) -> bool:
        """False si no hay llave configurada: no se puede guardar ninguna clave."""

    @abstractmethod
    def cifrar(self, texto: str) -> str:
        """Devuelve el texto cifrado (token en ASCII)."""

    @abstractmethod
    def descifrar(self, token: str) -> str:
        """Devuelve el texto original o lanza ClaveNoDescifrableError."""


class CifradorDeshabilitado(CifradorClaves):
    """Cifrador usado cuando FIRMA_CLAVE_KEY no esta definida."""

    @property
    def habilitado(self) -> bool:
        return False

    def cifrar(self, texto: str) -> str:
        raise DomainValidationError(MENSAJE_SIN_LLAVE)

    def descifrar(self, token: str) -> str:
        # No es la clave la que esta mal sino la configuracion: volver a subir la firma no lo arreglaria.
        raise DomainValidationError(MENSAJE_SIN_LLAVE_PARA_USAR)
