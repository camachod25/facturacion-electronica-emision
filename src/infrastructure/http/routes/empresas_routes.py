from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any

from flask import Blueprint, jsonify, request

from src.application.empresas.dtos.delete_empresas_dto import DeleteEmpresaInput
from src.application.empresas.dtos.get_empresas_dto import GetEmpresaInput, GetEmpresaOutput
from src.application.empresas.dtos.list_empresas_dto import ListEmpresasInput
from src.application.empresas.dtos.upsert_empresas_dto import CAMPOS_CALCULADOS, UpsertEmpresaInput
from src.shared.result import error_from_exception


empresas_bp = Blueprint("empresas", __name__)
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


def _build_get_input(identifier: str) -> GetEmpresaInput:
    key = request.args.get("key", "")
    if key == "id":
        return GetEmpresaInput(id=int(identifier))
    if key == "ruc":
        return GetEmpresaInput(ruc=identifier)
    if identifier.isdigit() and len(identifier) < 13:
        return GetEmpresaInput(id=int(identifier))
    return GetEmpresaInput(ruc=identifier)


def _build_delete_input(identifier: str) -> DeleteEmpresaInput:
    key = request.args.get("key", "")
    if key == "id":
        return DeleteEmpresaInput(id=int(identifier))
    if key == "ruc":
        return DeleteEmpresaInput(ruc=identifier)
    if identifier.isdigit() and len(identifier) < 13:
        return DeleteEmpresaInput(id=int(identifier))
    return DeleteEmpresaInput(ruc=identifier)


@empresas_bp.post("")
def upsert_empresa():
    try:
        payload = request.get_json() or {}
        for campo in CAMPOS_CALCULADOS:
            if campo in payload:  # mismo error que una clave desconocida del dataclass
                raise TypeError(f"UpsertEmpresaInput.__init__() got an unexpected keyword argument '{campo}'")
        dto = UpsertEmpresaInput(**payload)
        result = _get_container().upsert_empresa_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)


@empresas_bp.get("/listar")
def list_empresas():
    try:
        args = request.args.to_dict()
        dto = ListEmpresasInput(
            page=_parse_int(args.get("page")) or 1,
            ruc=args.get("ruc"),
            razon_social=args.get("razon_social"),
            direccion_matriz=args.get("direccion_matriz"),
            correo=args.get("correo"),
            telefono=args.get("telefono"),
            nombre_comercial=args.get("nombre_comercial"),
            contribuyente_especial=args.get("contribuyente_especial"),
            obligado_contabilidad=args.get("obligado_contabilidad"),
            contribuyente_rimpe=args.get("contribuyente_rimpe"),
            agente_retencion=_parse_int(args.get("agente_retencion")),
            gran_contribuyente=args.get("gran_contribuyente"),
        )
        result = _get_container().list_empresas_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)


@empresas_bp.get("/<identifier>")
def get_empresa(identifier: str):
    try:
        dto = _build_get_input(identifier)
        result = _get_container().get_empresa_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)


@empresas_bp.delete("/<identifier>")
def delete_empresa(identifier: str):
    try:
        dto = _build_delete_input(identifier)
        result = _get_container().delete_empresas_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)


def _archivo_respuesta(result):
    if result.is_failure:
        status = 404 if result.error.code == "ENTITY_NOT_FOUND" else 400
        return jsonify({"status": "error", "error": result.error.__dict__}), status
    return jsonify({"status": "success", "data": _serialize(GetEmpresaOutput.from_domain(result.value))}), 200


@empresas_bp.put("/<ruc>/firma")
def subir_firma(ruc: str):
    """Body: {"contenido": "<.p12 en base64>", "clave": "<clave de la firma>", "guardar_clave": false}.

    Con "guardar_clave": true la clave se guarda cifrada (requiere FIRMA_CLAVE_KEY) y las emisiones pueden omitir
    clave_firma. Sin el (o con false) no se guarda y se borra la que hubiera.
    """
    try:
        cuerpo = request.get_json(silent=True)
        cuerpo = cuerpo if isinstance(cuerpo, dict) else {}
        result = _get_container().subir_firma_empresa_use_case.execute(
            ruc, cuerpo.get("contenido"), cuerpo.get("clave"), cuerpo.get("guardar_clave", False)
        )
        return _archivo_respuesta(result)
    except Exception as exc:
        return _error_response(exc)


@empresas_bp.delete("/<ruc>/firma/clave")
def eliminar_clave_firma(ruc: str):
    """Borra la clave guardada de la firma; desde entonces cada emision debe enviar clave_firma."""
    try:
        return _archivo_respuesta(_get_container().eliminar_clave_firma_use_case.execute(ruc))
    except Exception as exc:
        return _error_response(exc)


@empresas_bp.put("/<ruc>/logo")
def subir_logo(ruc: str):
    """Body: {"contenido": "<PNG o JPEG en base64>"}."""
    try:
        cuerpo = request.get_json(silent=True)
        cuerpo = cuerpo if isinstance(cuerpo, dict) else {}
        result = _get_container().subir_logo_empresa_use_case.execute(ruc, cuerpo.get("contenido"))
        return _archivo_respuesta(result)
    except Exception as exc:
        return _error_response(exc)
