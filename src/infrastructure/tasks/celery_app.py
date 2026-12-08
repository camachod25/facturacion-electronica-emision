from celery import Celery
from celery.schedules import crontab
from kombu import Queue

from src.composition.config import get_config

cfg = get_config()

celery_app = Celery(
    __name__,
    broker=cfg.celery_broker,
    backend=cfg.celery_backend,
    include=[
        "src.infrastructure.tasks.emitir_documentos_task",
        "src.infrastructure.tasks.log_signals",
        "src.infrastructure.tasks.purgar_logs_task",
        "src.infrastructure.tasks.reprocesar_emision_task",
        "src.infrastructure.tasks.rides_task",
    ],
)

celery_app.conf.update(
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    worker_max_tasks_per_child=50,
    task_time_limit=1200,
    task_soft_time_limit=900,
    broker_transport_options={"visibility_timeout": 3600},
    task_ignore_result=False,
    result_expires=300,
    result_persistent=False,
    result_backend_transport_options={"visibility_timeout": 3600},
    worker_pool="prefork",
    task_track_started=True,
    task_queues=(
        Queue("default"),
        Queue("rides"),
    ),
    task_default_queue="default",
    task_routes={
        "documentos.emitir": {"queue": "default"},
        "logs.purgar": {"queue": "default"},
        "emision.reprocesar_pendientes": {"queue": "default"},
        "emision.reprocesar_empresa": {"queue": "default"},
        # Generar PDF consume CPU: va en su propia cola para no frenar la emision.
        "rides.generar": {"queue": "rides"},
        "rides.generar_historicos": {"queue": "rides"},
        "rides.generar_historicos_lote": {"queue": "rides"},
        "rides.repasar_recientes": {"queue": "rides"},
    },
)

# Tareas periodicas (requieren el servicio `celery beat`).
celery_app.conf.beat_schedule = {
    "purgar-logs-diario": {
        "task": "logs.purgar",
        "schedule": crontab(minute=0, hour=cfg.log_purge_cron_hour),
    },
    "reprocesar-emision-pendiente": {
        "task": "emision.reprocesar_pendientes",
        "schedule": crontab(minute=15),
    },
    # Red de seguridad: genera los RIDE que no salieron al guardar el XML (p. ej. si el worker estaba caido)
    "repasar-rides-recientes": {
        "task": "rides.repasar_recientes",
        "schedule": crontab(minute=45, hour=f"*/{max(1, cfg.rides_repaso_cada_horas)}"),
    },
}
celery_app.conf.timezone = "America/Guayaquil"
