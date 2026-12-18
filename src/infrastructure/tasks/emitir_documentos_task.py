from src.application.emision.dtos.factura.batch_dto import EmpresaScope
from src.composition.container import container
from src.infrastructure.tasks.celery_app import celery_app


@celery_app.task(bind=True, name="documentos.emitir")
def emitir_documentos_task(self, tipo: str, payload: dict):
    """Emision completa de un lote de comprobantes del `tipo` indicado ('facturas', 'notas_credito', ...)."""
    scope = EmpresaScope(ruc=payload["ruc"])
    result = container.emision[tipo].emitir.execute(
        scope=scope, clave_firma=payload.get("clave_firma"), documentos=payload["documentos"]
    )
    if result.is_failure:
        raise Exception(result.error.message)
    return {"message": result.value.message, "documentos": [d.__dict__ for d in result.value.facturas]}
