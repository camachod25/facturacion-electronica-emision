"""Helpers de parseo/validacion compartidos por los DTO de recepcion de comprobantes."""
from __future__ import annotations

from dataclasses import fields
from datetime import datetime
from typing import Any

from src.domain.errors.domain_errors import DomainValidationError


def build(cls, data: dict[str, Any]):
    """Instancia el dataclass ignorando claves desconocidas (el API anterior las toleraba)."""
    nombres = {f.name for f in fields(cls)}
    return cls(**{k: v for k, v in data.items() if k in nombres})


def parse_date(value: str, nombre: str):
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    raise DomainValidationError(
        f"{nombre} invalida. Formatos aceptados: YYYY-MM-DD, DD-MM-YYYY o DD/MM/YYYY."
    )


def parse_optional_datetime(value: str | None, nombre: str) -> datetime | None:
    if value is None or not str(value).strip():
        return None
    return parse_datetime(value, nombre)


def parse_datetime(value: str, nombre: str) -> datetime:
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%d-%m-%Y %H:%M:%S",
        "%d/%m/%Y %H:%M:%S",
    ):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise DomainValidationError(
        f"{nombre} invalida. Formatos aceptados: YYYY-MM-DD HH:MM:SS, YYYY-MM-DDTHH:MM:SS, "
        "DD-MM-YYYY HH:MM:SS o DD/MM/YYYY HH:MM:SS."
    )


def coerce_int(value: int | str, nombre: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise DomainValidationError(f"{nombre} debe ser un entero.") from exc


def coerce_optional_int(value: int | str | None, nombre: str) -> int | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    return coerce_int(value, nombre)


def coerce_float(value: int | float | str, nombre: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise DomainValidationError(f"{nombre} debe ser numerico.") from exc


def strip_or_none(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def isoformat_or_none(value: datetime | None) -> str | None:
    return value.isoformat(sep=" ") if value is not None else None
