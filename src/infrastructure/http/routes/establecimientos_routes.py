from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any

from flask import Blueprint, jsonify, request

from src.application.establecimientos.dtos.delete_establecimientos_dto import (
    DeleteEstablecimientoInput,
)
from src.application.establecimientos.dtos.get_establecimientos_dto import (
    GetEstablecimientoInput,
)
from src.application.establecimientos.dtos.list_establecimientos_dto import (
    ListEstablecimientosInput,
)
from src.application.establecimientos.dtos.upsert_establecimientos_dto import (
    UpsertEstablecimientoInput,
)
from src.shared.result import error_from_exception


establecimientos_bp = Blueprint("establecimientos", __name__)
_container_override: Any | None = None


def _serialize(value: Any):
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, list):
        return [_serialize(item) for item in value]
    return value


def _get_container():
    if _container_override is not None:
        return _container_override
    from src.composition.container import container
    return container


def _error_response(exc: Exception):
    err = error_from_exception(exc)
    return jsonify({"status": "error", "error": err.__dict__}), 400


def _parse_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    return int(value)


@establecimientos_bp.post("")
def upsert_establecimiento():
    try:
        dto = UpsertEstablecimientoInput(**(request.get_json() or {}))
        result = _get_container().upsert_establecimiento_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)


@establecimientos_bp.get("/listar")
def list_establecimientos():
    try:
        args = request.args.to_dict()
        dto = ListEstablecimientosInput(
            page=_parse_int(args.get("page")) or 1,
            id_empresa=_parse_int(args.get("id_empresa")),
            establecimiento=args.get("establecimiento"),
            alias=args.get("alias"),
            direccion=args.get("direccion"),
        )
        result = _get_container().list_establecimientos_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)


@establecimientos_bp.get("/buscar")
def get_establecimiento():
    try:
        args = request.args.to_dict()
        dto = GetEstablecimientoInput(
            id=_parse_int(args.get("id")),
            id_empresa=_parse_int(args.get("id_empresa")),
            establecimiento=args.get("establecimiento"),
        )
        result = _get_container().get_establecimiento_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)


@establecimientos_bp.delete("/eliminar")
def delete_establecimiento():
    try:
        args = request.args.to_dict()
        dto = DeleteEstablecimientoInput(
            id=_parse_int(args.get("id")),
            id_empresa=_parse_int(args.get("id_empresa")),
            establecimiento=args.get("establecimiento"),
        )
        result = _get_container().delete_establecimientos_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)
