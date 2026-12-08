from src.composition.container import container
from src.infrastructure.tasks.celery_app import celery_app

_PAGE_SIZE = 200


@celery_app.task(bind=True, name="emision.reprocesar_pendientes")
def reprocesar_pendientes_task(self):
    """Tarea programada (Celery beat, cada hora): encola el reproceso de cada empresa, todas las empresas."""
    rucs: list[str] = []
    page = 1
    while True:
        lote = container.empresas_repository.listar(page=page, limit=_PAGE_SIZE)
        rucs.extend(str(e.ruc) for e in lote)
        if len(lote) < _PAGE_SIZE:
            break
        page += 1
    # Una tarea por empresa: cada una tiene su propio limite de tiempo y un fallo no afecta a las demas.
    for ruc in rucs:
        reprocesar_empresa_task.delay(ruc)
    return {"empresas": len(rucs)}


@celery_app.task(bind=True, name="emision.reprocesar_empresa")
def reprocesar_empresa_task(self, ruc: str):
    """Retoma los comprobantes de la empresa: enviar al SRI -> validar en el SRI -> correo."""
    resultado = container.reprocesar_pendientes_use_case.execute(ruc)
    if resultado.is_failure:
        raise Exception(resultado.error.message)
    return {
        "ruc": ruc,
        "tipos": {t: o.__dict__ for t, o in resultado.value.por_tipo.items() if any(o.__dict__.values())},
    }
