from __future__ import annotations

from dataclasses import dataclass
import re

from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class Ambiente:
    valor: int

    def __post_init__(self) -> None:
        if not isinstance(self.valor, int) or self.valor <= 0:
            raise DomainValidationError("Ambiente invalido. Debe ser entero mayor a cero.")


@dataclass(frozen=True)
class TipoEmision:
    valor: int

    def __post_init__(self) -> None:
        if not isinstance(self.valor, int) or self.valor <= 0:
            raise DomainValidationError("Tipo de emision invalido. Debe ser entero mayor a cero.")


@dataclass(frozen=True)
class CodigoDocumento:
    valor: str

    _PATRON = re.compile(r"^\d{2}$")

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self._PATRON.match(self.valor):
            raise DomainValidationError("Codigo de documento invalido. Debe tener 2 digitos.")


@dataclass(frozen=True)
class Establecimiento:
    valor: str

    _PATRON = re.compile(r"^\d{3}$")

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self._PATRON.match(self.valor):
            raise DomainValidationError("Establecimiento invalido. Debe tener 3 digitos.")


@dataclass(frozen=True)
class PuntoEmision:
    valor: str

    _PATRON = re.compile(r"^\d{3}$")

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self._PATRON.match(self.valor):
            raise DomainValidationError("Punto de emision invalido. Debe tener 3 digitos.")


@dataclass(frozen=True)
class Secuencial:
    valor: str

    _PATRON = re.compile(r"^\d{9}$")

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self._PATRON.match(self.valor):
            raise DomainValidationError("Secuencial invalido. Debe tener 9 digitos.")


@dataclass(frozen=True)
class ClaveAcceso:
    valor: str

    _PATRON = re.compile(r"^\d{49}$")

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self._PATRON.match(self.valor):
            raise DomainValidationError("Clave de acceso invalida. Debe tener 49 digitos.")


@dataclass(frozen=True)
class TipoIdentificacion:
    valor: str

    _PATRON = re.compile(r"^[A-Za-z0-9]{1,2}$")

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self._PATRON.match(self.valor.strip()):
            raise DomainValidationError("Tipo de identificacion invalido.")


@dataclass(frozen=True)
class IdentificacionTributaria:
    valor: str

    _PATRON = re.compile(r"^[A-Za-z0-9]{1,20}$")

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self._PATRON.match(self.valor.strip()):
            raise DomainValidationError("Identificacion tributaria invalida.")


@dataclass(frozen=True)
class CodigoCatalogo:
    valor: str

    _PATRON = re.compile(r"^[A-Za-z0-9]{1,10}$")

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self._PATRON.match(self.valor.strip()):
            raise DomainValidationError("Codigo de catalogo invalido.")


@dataclass(frozen=True)
class NumeroDocumentoSustento:
    valor: str

    _PATRON = re.compile(r"^(\d{3}-\d{3}-\d{9}|\d{15}|\d{17})$")

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self._PATRON.match(self.valor.strip()):
            raise DomainValidationError(
                "Numero de documento de sustento invalido. Use 001-001-000000001 o 15 digitos."
            )


@dataclass(frozen=True)
class NumeroAutorizacion:
    valor: str

    _PATRON = re.compile(r"^\d{10,49}$")

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self._PATRON.match(self.valor.strip()):
            raise DomainValidationError("Numero de autorizacion invalido.")


@dataclass(frozen=True)
class PlacaVehicular:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip() or len(self.valor.strip()) > 20:
            raise DomainValidationError("Placa invalida. Debe tener entre 1 y 20 caracteres.")


@dataclass(frozen=True)
class CodigoRetencion:
    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip() or len(self.valor.strip()) > 20:
            raise DomainValidationError("Codigo de retencion invalido.")
