from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any

from flask import Blueprint, jsonify, request

from src.application.catalogos.dtos.create_catalogos_dto import (
    CreateCatAmbienteInput,
    CreateCatCodigoSustentoInput,
    CreateCatDocumentoSustentoInput,
    CreateCatFormaPagoInput,
    CreateCatImpuestoInput,
    CreateCatImpuestoRetencionInput,
    CreateCatRetencionIsdInput,
    CreateCatRetencionIvaInput,
    CreateCatRetencionIvaPreRentaInput,
    CreateCatRetencionRentaInput,
    CreateCatTarifaIceInput,
    CreateCatTarifaIvaInput,
    CreateCatTipoComprobanteInput,
    CreateCatTipoEmisionInput,
    CreateCatTipoIdentificacionInput,
)
from src.application.catalogos.dtos.delete_catalogos_dto import (
    DeleteCatAmbienteInput,
    DeleteCatCodigoSustentoInput,
    DeleteCatDocumentoSustentoInput,
    DeleteCatFormaPagoInput,
    DeleteCatImpuestoInput,
    DeleteCatImpuestoRetencionInput,
    DeleteCatRetencionIsdInput,
    DeleteCatRetencionIvaInput,
    DeleteCatRetencionIvaPreRentaInput,
    DeleteCatRetencionRentaInput,
    DeleteCatTarifaIceInput,
    DeleteCatTarifaIvaInput,
    DeleteCatTipoComprobanteInput,
    DeleteCatTipoEmisionInput,
    DeleteCatTipoIdentificacionInput,
)
from src.application.catalogos.dtos.get_catalogos_dto import (
    GetCatAmbienteInput,
    GetCatCodigoSustentoInput,
    GetCatDocumentoSustentoInput,
    GetCatFormaPagoInput,
    GetCatImpuestoInput,
    GetCatImpuestoRetencionInput,
    GetCatRetencionIsdInput,
    GetCatRetencionIvaInput,
    GetCatRetencionIvaPreRentaInput,
    GetCatRetencionRentaInput,
    GetCatTarifaIceInput,
    GetCatTarifaIvaInput,
    GetCatTipoComprobanteInput,
    GetCatTipoEmisionInput,
    GetCatTipoIdentificacionInput,
)
from src.application.catalogos.dtos.list_catalogos_dto import (
    ListCatAmbienteInput,
    ListCatCodigoSustentoInput,
    ListCatDocumentoSustentoInput,
    ListCatFormaPagoInput,
    ListCatImpuestoInput,
    ListCatImpuestoRetencionInput,
    ListCatRetencionIsdInput,
    ListCatRetencionIvaInput,
    ListCatRetencionIvaPreRentaInput,
    ListCatRetencionRentaInput,
    ListCatTarifaIceInput,
    ListCatTarifaIvaInput,
    ListCatTipoComprobanteInput,
    ListCatTipoEmisionInput,
    ListCatTipoIdentificacionInput,
)
from src.shared.result import error_from_exception

catalogos_bp = Blueprint("catalogos", __name__)
_container_override: Any | None = None

_CATALOG_CONFIG: dict[str, dict[str, Any]] = {
    "cat_ambientes": {
        "create": CreateCatAmbienteInput,
        "get": GetCatAmbienteInput,
        "list": ListCatAmbienteInput,
        "delete": DeleteCatAmbienteInput,
        "key_field": "codigo",
        "key_type": int,
        "int_filters": {"page", "limit", "codigo"},
        "float_filters": set(),
    },
    "cat_codigo_sustento": {
        "create": CreateCatCodigoSustentoInput,
        "get": GetCatCodigoSustentoInput,
        "list": ListCatCodigoSustentoInput,
        "delete": DeleteCatCodigoSustentoInput,
        "key_field": "codigo",
        "key_type": str,
        "int_filters": {"page", "limit"},
        "float_filters": set(),
    },
    "cat_documentos_sustento": {
        "create": CreateCatDocumentoSustentoInput,
        "get": GetCatDocumentoSustentoInput,
        "list": ListCatDocumentoSustentoInput,
        "delete": DeleteCatDocumentoSustentoInput,
        "key_field": "codigo",
        "key_type": int,
        "int_filters": {"page", "limit", "codigo"},
        "float_filters": set(),
    },
    "cat_formas_pago": {
        "create": CreateCatFormaPagoInput,
        "get": GetCatFormaPagoInput,
        "list": ListCatFormaPagoInput,
        "delete": DeleteCatFormaPagoInput,
        "key_field": "codigo",
        "key_type": str,
        "int_filters": {"page", "limit"},
        "float_filters": set(),
    },
    "cat_impuestos": {
        "create": CreateCatImpuestoInput,
        "get": GetCatImpuestoInput,
        "list": ListCatImpuestoInput,
        "delete": DeleteCatImpuestoInput,
        "key_field": "codigo",
        "key_type": int,
        "int_filters": {"page", "limit", "codigo"},
        "float_filters": set(),
    },
    "cat_impuestos_retencion": {
        "create": CreateCatImpuestoRetencionInput,
        "get": GetCatImpuestoRetencionInput,
        "list": ListCatImpuestoRetencionInput,
        "delete": DeleteCatImpuestoRetencionInput,
        "key_field": "codigo",
        "key_type": int,
        "int_filters": {"page", "limit", "codigo"},
        "float_filters": set(),
    },
    "cat_retencion_isd": {
        "create": CreateCatRetencionIsdInput,
        "get": GetCatRetencionIsdInput,
        "list": ListCatRetencionIsdInput,
        "delete": DeleteCatRetencionIsdInput,
        "key_field": "codigo",
        "key_type": int,
        "int_filters": {"page", "limit", "codigo"},
        "float_filters": {"porcentaje"},
    },
    "cat_retencion_iva": {
        "create": CreateCatRetencionIvaInput,
        "get": GetCatRetencionIvaInput,
        "list": ListCatRetencionIvaInput,
        "delete": DeleteCatRetencionIvaInput,
        "key_field": "codigo",
        "key_type": int,
        "int_filters": {"page", "limit", "codigo"},
        "float_filters": {"porcentaje"},
    },
    "cat_retencion_ivapre_renta": {
        "create": CreateCatRetencionIvaPreRentaInput,
        "get": GetCatRetencionIvaPreRentaInput,
        "list": ListCatRetencionIvaPreRentaInput,
        "delete": DeleteCatRetencionIvaPreRentaInput,
        "key_field": "codigo",
        "key_type": int,
        "int_filters": {"page", "limit", "codigo"},
        "float_filters": {"porcentaje"},
    },
    "cat_retencion_renta": {
        "create": CreateCatRetencionRentaInput,
        "get": GetCatRetencionRentaInput,
        "list": ListCatRetencionRentaInput,
        "delete": DeleteCatRetencionRentaInput,
        "key_field": "id",
        "key_type": int,
        "int_filters": {"page", "limit", "id"},
        "float_filters": {"porcentaje_desde", "porcentaje_hasta"},
    },
    "cat_tarifa_ice": {
        "create": CreateCatTarifaIceInput,
        "get": GetCatTarifaIceInput,
        "list": ListCatTarifaIceInput,
        "delete": DeleteCatTarifaIceInput,
        "key_field": "codigo",
        "key_type": int,
        "int_filters": {"page", "limit", "codigo"},
        "float_filters": {"tarifa_advalorem", "tarifa_especifica"},
    },
    "cat_tarifa_iva": {
        "create": CreateCatTarifaIvaInput,
        "get": GetCatTarifaIvaInput,
        "list": ListCatTarifaIvaInput,
        "delete": DeleteCatTarifaIvaInput,
        "key_field": "codigo",
        "key_type": int,
        "int_filters": {"page", "limit", "codigo"},
        "float_filters": {"porcentaje"},
    },
    "cat_tipo_comprobantes": {
        "create": CreateCatTipoComprobanteInput,
        "get": GetCatTipoComprobanteInput,
        "list": ListCatTipoComprobanteInput,
        "delete": DeleteCatTipoComprobanteInput,
        "key_field": "codigo",
        "key_type": str,
        "int_filters": {"page", "limit", "cod_portal_sri"},
        "float_filters": set(),
    },
    "cat_tipo_emision": {
        "create": CreateCatTipoEmisionInput,
        "get": GetCatTipoEmisionInput,
        "list": ListCatTipoEmisionInput,
        "delete": DeleteCatTipoEmisionInput,
        "key_field": "codigo",
        "key_type": int,
        "int_filters": {"page", "limit", "codigo"},
        "float_filters": set(),
    },
    "cat_tipo_identificacion": {
        "create": CreateCatTipoIdentificacionInput,
        "get": GetCatTipoIdentificacionInput,
        "list": ListCatTipoIdentificacionInput,
        "delete": DeleteCatTipoIdentificacionInput,
        "key_field": "codigo",
        "key_type": str,
        "int_filters": {"page", "limit"},
        "float_filters": set(),
    },
}


def _serialize(value: Any) -> Any:
    if is_dataclass(value):
        return asdict(value)
    return value


def _error_response(exc: Exception):
    err = error_from_exception(exc)
    return jsonify({"status": "error", "error": err.__dict__}), 400


def _catalog_config(catalogo: str) -> dict[str, Any]:
    conf = _CATALOG_CONFIG.get(catalogo)
    if conf is None:
        raise ValueError(f"Catalogo no soportado: {catalogo}")
    return conf


def _parse_filters(catalogo: str, args: dict[str, str]) -> dict[str, Any]:
    conf = _catalog_config(catalogo)
    int_filters = conf["int_filters"]
    float_filters = conf["float_filters"]
    parsed: dict[str, Any] = {}

    for key, value in args.items():
        if value == "":
            continue
        if key in int_filters:
            parsed[key] = int(value)
        elif key in float_filters:
            parsed[key] = float(value)
        else:
            parsed[key] = value

    return parsed


def _get_container():
    if _container_override is not None:
        return _container_override
    from src.composition.container import container
    return container


@catalogos_bp.post("/<catalogo>")
def create_catalogo(catalogo: str):
    try:
        conf = _catalog_config(catalogo)
        dto = conf["create"](**(request.get_json() or {}))
        result = _get_container().create_catalogos_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)


@catalogos_bp.get("/<catalogo>/<clave>")
def get_catalogo(catalogo: str, clave: str):
    try:
        conf = _catalog_config(catalogo)
        key_field = conf["key_field"]
        key_type = conf["key_type"]
        dto = conf["get"](**{key_field: key_type(clave)})
        result = _get_container().get_catalogos_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)


@catalogos_bp.get("/<catalogo>")
def list_catalogos(catalogo: str):
    try:
        conf = _catalog_config(catalogo)
        filters = _parse_filters(catalogo, request.args.to_dict())
        dto = conf["list"](**filters)
        result = _get_container().list_catalogos_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)


@catalogos_bp.delete("/<catalogo>/<clave>")
def delete_catalogo(catalogo: str, clave: str):
    try:
        conf = _catalog_config(catalogo)
        key_field = conf["key_field"]
        key_type = conf["key_type"]
        dto = conf["delete"](**{key_field: key_type(clave)})
        result = _get_container().delete_catalogos_use_case.execute(dto)
        if result.is_failure:
            return jsonify({"status": "error", "error": result.error.__dict__}), 400
        return jsonify({"status": "success", "data": _serialize(result.value)}), 200
    except Exception as exc:
        return _error_response(exc)
