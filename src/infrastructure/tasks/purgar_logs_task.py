from src.application.logs.use_cases.purge_logs import PurgeLogsInput
from src.composition.config import get_config
from src.composition.container import container
from src.infrastructure.tasks.celery_app import celery_app


@celery_app.task(bind=True, name="logs.purgar")
def purgar_logs_task(self):
    """Tarea programada (Celery beat): aplica la politica de retencion de logs configurada en el .env."""
    cfg = get_config()
    resultado = container.purge_logs_use_case.execute(
        PurgeLogsInput(dias_corto=cfg.log_retention_days, dias_largo=cfg.log_retention_days_errors)
    )
    if resultado.is_failure:
        raise Exception(resultado.error.message)
    return {"eliminados_corto": resultado.value.eliminados_corto, "eliminados_largo": resultado.value.eliminados_largo}
