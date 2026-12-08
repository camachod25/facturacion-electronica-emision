"""Senales de Celery: cada tarea ejecuta con su id como referencia de log y sus fallos quedan registrados."""
from celery.signals import task_failure, task_postrun, task_prerun

from src.application.logs import context
from src.composition.container import container


@task_prerun.connect
def _inicio(task_id=None, task=None, **_):
    context.set_referencia(task_id)
    context.set_id_empresa(None)
    container.activity_logger.info("task.inicio", f"Inicia {task.name}", modulo="tasks", contexto={"tarea": task.name})


@task_postrun.connect
def _fin(task_id=None, task=None, state=None, **_):
    container.activity_logger.info(
        "task.fin", f"Termina {task.name}: {state}", modulo="tasks", contexto={"tarea": task.name, "estado": state}
    )
    context.set_referencia(None)


@task_failure.connect
def _fallo(task_id=None, exception=None, sender=None, **_):
    container.activity_logger.critical(
        "task.fallo", f"Falla {getattr(sender, 'name', '')}: {exception}", modulo="tasks", exc=exception,
        contexto={"tarea": getattr(sender, "name", None)},
    )
