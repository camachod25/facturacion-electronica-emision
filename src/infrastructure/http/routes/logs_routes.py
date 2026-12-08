from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import datetime, timedelta
from typing import Any

from flask import Blueprint, jsonify, request

from src.application.logs.dtos.logs_dto import ListLogsInput
from src.domain.errors.domain_errors import DomainValidationError
from src.shared.result import error_from_exception

logs_bp = Blueprint("logs", __name__)
_container_override: Any | None = None


def _serialize(value: Any):
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, list):
        return [_serialize(v) for v in value]
    return value


def _get_container():
    if _container_override is not None:
        return _container_override
    from src.composition.container import container
    return container


def _fail(error):
    return jsonify({"status": "error", "error": error.__dict__}), (404 if error.code == "ENTITY_NOT_FOUND" else 400)


def _int(valor: str | None) -> int | None:
    return int(valor) if valor not in (None, "") else None


@logs_bp.get("")
def listar_logs():
    try:
        a = request.args.to_dict()
        dto = ListLogsInput(
            page=_int(a.get("page")) or 1, id=_int(a.get("id")), tipo=a.get("tipo") or None,
            nivel_minimo=a.get("nivel_minimo") or None, fecha=a.get("fecha") or None,
            desde=a.get("desde") or None, hasta=a.get("hasta") or None, modulo=a.get("modulo") or None,
            evento=a.get("evento") or None, clave_acceso=a.get("clave_acceso") or None,
            id_empresa=_int(a.get("id_empresa")),
            referencia=a.get("referencia") or None, texto=a.get("texto") or None,
            ascendente=str(a.get("orden", "")).lower() == "asc",
        )
        result = _get_container().list_logs_use_case.execute(dto)
        if result.is_failure:
            return _fail(result.error)
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _fail(error_from_exception(exc))


@logs_bp.get("/documento/<clave_acceso>")
def timeline_documento(clave_acceso: str):
    """Todo lo que paso con un documento, en orden cronologico."""
    try:
        result = _get_container().documento_timeline_use_case.execute(clave_acceso)
        if result.is_failure:
            return _fail(result.error)
        return jsonify({"status": "success", "data": {"clave_acceso": clave_acceso, "eventos": _serialize(result.value)}}), 200
    except Exception as exc:
        return _fail(error_from_exception(exc))


@logs_bp.post("/purgar")
def purgar_logs():
    try:
        data = request.get_json(silent=True) or {}
        dias = int(data.get("dias", 0))
        if dias < 1:
            raise DomainValidationError("dias debe ser un entero mayor a cero.")
        nivel = data.get("nivel_maximo") or None
        borrados = _get_container().logs_repository.purgar(datetime.now() - timedelta(days=dias), nivel)
        return jsonify({"status": "success", "data": {"eliminados": borrados}}), 200
    except ValueError as exc:
        return _fail(error_from_exception(DomainValidationError(str(exc))))
    except Exception as exc:
        return _fail(error_from_exception(exc))
