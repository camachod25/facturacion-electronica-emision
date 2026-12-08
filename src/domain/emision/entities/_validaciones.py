from __future__ import annotations

from datetime import date, datetime

from src.domain.errors.domain_errors import DomainValidationError


def validar_id_entero_positivo(valor: object, campo: str) -> None:
    if not isinstance(valor, int) or valor <= 0:
        raise DomainValidationError(f"{campo} debe ser entero mayor a cero.")


def validar_texto_obligatorio(valor: object, campo: str, max_len: int) -> None:
    if not isinstance(valor, str) or not valor.strip():
        raise DomainValidationError(f"{campo} es obligatorio.")
    if len(valor.strip()) > max_len:
        raise DomainValidationError(f"{campo} excede la longitud maxima de {max_len}.")


def validar_texto_opcional(valor: object, campo: str, max_len: int) -> None:
    if valor is None:
        return
    if not isinstance(valor, str) or not valor.strip():
        raise DomainValidationError(f"{campo} debe ser texto cuando se envia.")
    if len(valor.strip()) > max_len:
        raise DomainValidationError(f"{campo} excede la longitud maxima de {max_len}.")


def validar_tipo(valor: object, tipo_esperado: type, campo: str) -> None:
    if not isinstance(valor, tipo_esperado):
        raise DomainValidationError(f"{campo} debe ser de tipo {tipo_esperado.__name__}.")


def validar_fecha(valor: object, campo: str) -> None:
    if not isinstance(valor, date) or isinstance(valor, datetime):
        raise DomainValidationError(f"{campo} debe ser date.")


def validar_datetime_opcional(valor: object, campo: str) -> None:
    if valor is None:
        return
    if not isinstance(valor, datetime):
        raise DomainValidationError(f"{campo} debe ser datetime.")


def validar_lista_instancias(lista: object, tipo_esperado: type, campo: str) -> None:
    if not isinstance(lista, list):
        raise DomainValidationError(f"{campo} debe ser una lista.")
    for item in lista:
        if not isinstance(item, tipo_esperado):
            raise DomainValidationError(
                f"Todos los elementos de {campo} deben ser de tipo {tipo_esperado.__name__}."
            )
