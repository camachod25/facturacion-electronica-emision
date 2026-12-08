from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any

from flask import Blueprint, jsonify, request

from src.application.puntos_emision.dtos.delete_puntos_emision_dto import (
    DeletePuntoEmisionInput,
)
from src.application.puntos_emision.dtos.get_puntos_emision_dto import GetPuntoEmisionInput
from src.application.puntos_emision.dtos.list_puntos_emision_dto import (
    ListPuntosEmisionInput,
)
from src.application.puntos_emision.dtos.upsert_puntos_emision_dto import (
    UpsertPuntoEmisionInput,
)
from src.shared.result import error_from_exception


puntos_emision_bp = Blueprint("puntos_emision", __name__)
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


def _parse_bool(value: Any) -> bool | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    return int(value)


@puntos_emision_bp.post("")
def upsert_punto_emision():
    try:
        dto = UpsertPuntoEmisionInput(**(request.get_json() or {}))
        result = _get_container().upsert_punto_emision_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)


@puntos_emision_bp.get("/listar")
def list_puntos_emision():
    try:
        args = request.args.to_dict()
        dto = ListPuntosEmisionInput(
            page=_parse_int(args.get("page")) or 1,
            id_establecimiento=_parse_int(args.get("id_establecimiento")),
            punto_emision=args.get("punto_emision"),
            activo=_parse_bool(args.get("activo")),
            ambiente=_parse_int(args.get("ambiente")),
            info_adicional=args.get("info_adicional"),
        )
        result = _get_container().list_puntos_emision_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)


@puntos_emision_bp.get("/buscar")
def get_punto_emision():
    try:
        args = request.args.to_dict()
        dto = GetPuntoEmisionInput(
            id=_parse_int(args.get("id")),
            id_establecimiento=_parse_int(args.get("id_establecimiento")),
            punto_emision=args.get("punto_emision"),
        )
        result = _get_container().get_punto_emision_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)


@puntos_emision_bp.delete("/eliminar")
def delete_punto_emision():
    try:
        args = request.args.to_dict()
        dto = DeletePuntoEmisionInput(
            id=_parse_int(args.get("id")),
            id_establecimiento=_parse_int(args.get("id_establecimiento")),
            punto_emision=args.get("punto_emision"),
            ambiente=_parse_int(args.get("ambiente")),
        )
        result = _get_container().delete_puntos_emision_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)
