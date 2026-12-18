from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any

from celery.result import AsyncResult
from flask import Blueprint, jsonify, request

from src.application.emision.dtos.factura.batch_dto import EmpresaScope
from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveDocumentosInput
from src.application.emision.dtos.factura.report_dto import DocumentoReporteFiltrosInput
from src.application.emision.specs import ESPECIFICACIONES
from src.domain.errors.domain_errors import DomainValidationError
from src.infrastructure.tasks.celery_app import celery_app
from src.infrastructure.tasks.emitir_documentos_task import emitir_documentos_task
from src.shared.result import error_from_exception

_STATUS_BY_CODE = {"ENTITY_NOT_FOUND": 404}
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


def _fail(error) -> tuple:
    return jsonify({"status": "error", "error": error.__dict__}), _STATUS_BY_CODE.get(error.code, 400)


def _respond(result, status: int = 200):
    if result.is_failure:
        return _fail(result.error)
    return jsonify({"status": "success", "data": _serialize(result.value)}), status


def _exception_response(exc: Exception):
    return _fail(error_from_exception(exc))


def _scope(data: dict) -> EmpresaScope:
    ruc = (data.get("ruc") or "").strip()
    if not ruc:
        raise DomainValidationError("ruc es obligatorio")
    return EmpresaScope(ruc=ruc)


def _clave_firma(data: dict) -> str | None:
    """clave_firma del body; ausente, vacia o solo espacios = None (usar la guardada de la empresa)."""
    valor = data.get("clave_firma")
    if isinstance(valor, str) and not valor.strip():
        return None
    return valor


def _body() -> dict:
    return request.get_json(silent=True) or {}


def _filtros_desde_query() -> DocumentoReporteFiltrosInput:
    args = request.args.to_dict()
    return DocumentoReporteFiltrosInput(
        ruc=args.get("ruc") or None,
        emitido_a=args.get("emitido_a") or args.get("destinatario") or None,
        fecha_desde=args.get("fecha_desde") or None,
        fecha_hasta=args.get("fecha_hasta") or None,
        estab=args.get("estab") or None,
        pto_emi=args.get("pto_emi") or None,
        secuencial=args.get("secuencial") or None,
        clave_acceso=args.get("clave_acceso") or None,
        estado=tuple(e for e in request.args.getlist("estado") if e),
        ambiente=int(args["ambiente"]) if args.get("ambiente") else None,
        page=int(args.get("page") or 1),
    )


def build_documento_blueprint(key: str) -> Blueprint:
    """Rutas de un tipo de comprobante emitido. Todas se apoyan en container.emision[key]."""
    spec = ESPECIFICACIONES[key]
    bp = Blueprint(f"emitidos_{key}", __name__)

    def servicios():
        return _get_container().emision[key]

    @bp.post("/recibir")
    def recibir():
        try:
            data = _body()
            lista = data.get(spec.clave_payload)
            if lista is None and spec.codigo == "guia_remision":
                lista = data.get("guias")  # nombre que aceptaba el API anterior
            dto = ReceiveDocumentosInput(scope=_scope(data), facturas=lista or [])
            return _respond(servicios().receive.execute(dto))
        except Exception as exc:
            return _exception_response(exc)

    @bp.post("/crear-xml")
    def crear_xml():
        try:
            data = _body()
            dto = CreateXMLFacturasInput(scope=_scope(data), clave_firma=_clave_firma(data))
            return _respond(servicios().create_xml.execute(dto))
        except Exception as exc:
            return _exception_response(exc)

    @bp.post("/enviar-sri")
    def enviar_sri():
        try:
            return _respond(servicios().send_sri.execute(_scope(_body())))
        except Exception as exc:
            return _exception_response(exc)

    @bp.post("/validar-sri")
    def validar_sri():
        try:
            return _respond(servicios().authorize.execute(_scope(_body())))
        except Exception as exc:
            return _exception_response(exc)

    @bp.post("/emitir")
    def emitir():
        try:
            data = _body()
            scope = _scope(data)
            if not data.get(spec.clave_payload):
                raise DomainValidationError(f"{spec.clave_payload} es obligatorio")
            clave_firma = _clave_firma(data)
            if clave_firma is None and not servicios().create_xml.tiene_clave_guardada(scope.ruc):
                raise DomainValidationError("Se necesita la contraseña de la firma.")
            payload = {"ruc": scope.ruc, "documentos": data[spec.clave_payload]}
            if clave_firma is not None:  # la clave guardada no viaja por la cola: la descifra el worker
                payload["clave_firma"] = clave_firma
            task = emitir_documentos_task.delay(key, payload)
            return jsonify({
                "status": "success",
                "data": {"message": f"Emision de {spec.plural} iniciada", "task_id": task.id},
            }), 202
        except Exception as exc:
            return _exception_response(exc)

    @bp.get("/emitir/estado/<task_id>")
    def emitir_estado(task_id: str):
        try:
            result = AsyncResult(task_id, app=celery_app)
            payload = {
                "task_id": task_id,
                "state": result.state,
                "result": result.result if result.successful() else None,
                "error": str(result.result) if result.failed() else None,
            }
            status = 202 if result.state in ("PENDING", "STARTED", "RETRY") else (500 if result.failed() else 200)
            return jsonify({"status": "success" if status != 500 else "error", "data": payload}), status
        except Exception as exc:
            return _exception_response(exc)

    @bp.post("/consultar-emitidas")
    def consultar_emitidas():
        try:
            return _respond(servicios().consultar.execute(_scope(_body())))
        except Exception as exc:
            return _exception_response(exc)

    @bp.post("/consolidar")
    def consolidar():
        try:
            data = _body()
            return _respond(servicios().consolidar.execute(_scope(data), data.get("clave_acceso")))
        except Exception as exc:
            return _exception_response(exc)

    @bp.post("/anular")
    def anular():
        try:
            data = _body()
            return _respond(servicios().anular.execute(_scope(data), data.get("clave_acceso")))
        except Exception as exc:
            return _exception_response(exc)

    @bp.post("/enviar-email")
    def enviar_email():
        try:
            data = _body()
            result = servicios().send_email.execute(
                _scope(data), clave_acceso=data.get("clave_acceso"), para=data.get("para")
            )
            return _respond(result)
        except Exception as exc:
            return _exception_response(exc)

    def _archivo(tipo: str):
        try:
            args = request.args.to_dict()
            result = servicios().archivo.execute(args.get("clave_acceso"), tipo)
            if result.is_failure:
                return _fail(result.error)
            return jsonify({
                "status": "success",
                "data": {tipo: result.value.contenido, "mime_type": result.value.mime_type},
            }), 200
        except Exception as exc:
            return _exception_response(exc)

    @bp.get("/xml")
    def xml_autorizado():
        return _archivo("xml")

    @bp.get("/ride")
    def ride():
        return _archivo("ride")

    @bp.get("/listar")
    def listar():
        try:
            result = servicios().listar.execute(_filtros_desde_query())
            if result.is_failure:
                return _fail(result.error)
            v = result.value
            data = {
                # las columnas dependen del tipo; el numero se llama distinto (num_factura, num_nota_credito...)
                "items": [
                    {(spec.num_key if k == "numero" else k): val for k, val in fila.valores.items()} for fila in v.items
                ],
                "page": v.page,
                "page_size": v.page_size,
                "total": v.total,
                "total_pages": v.total_pages,
                spec.totales_key: v.totales.valores,
            }
            return jsonify({"status": "success", "data": data}), 200
        except Exception as exc:
            return _exception_response(exc)

    @bp.get("/exportar")
    def exportar():
        try:
            return _respond(servicios().exportar.execute(_filtros_desde_query()))
        except Exception as exc:
            return _exception_response(exc)

    return bp
