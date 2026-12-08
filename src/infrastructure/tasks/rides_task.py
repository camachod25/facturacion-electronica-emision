"""Generacion de RIDE en segundo plano (cola `rides`, worker `celery_rides`).

- `rides.generar`: el RIDE de un XML recien guardado (emitido sin correo).
- `rides.generar_historicos`: recorre TODOS los emitidos autorizados y genera los RIDE que falten.
  Se lanza a mano, una vez:
      celery -A src.infrastructure.tasks.celery_app.celery_app call rides.generar_historicos
  Se puede repetir sin problema: los RIDE que ya estan guardados se saltan. Para retomar un origen desde un id:
      celery -A ... call rides.generar_historicos_lote --args='["facturas", 123456]'
- `rides.repasar_recientes`: lo programa celery beat cada RIDES_REPASO_CADA_HORAS (3 por defecto). Igual que el
  historico, pero solo con los XML guardados en los ultimos RIDES_REPASO_DIAS (3 por defecto): genera los RIDE que no
  salieron al guardar el XML (worker caido, reintentos agotados).
"""
from datetime import datetime, timedelta

from src.application.rides.ports.xmls_para_ride_repository import ORIGENES
from src.composition.config import get_config
from src.composition.container import container
from src.infrastructure.tasks.celery_app import celery_app

_TAMANO_LOTE = 50


@celery_app.task(bind=True, name="rides.generar", max_retries=2, default_retry_delay=60)
def generar_ride_task(self, ruta_xml: str, logo: str | None, clave_acceso: str):
    try:
        generado = container.ride_builder.generar_si_falta(ruta_xml, logo, clave_acceso)
    except Exception as exc:
        raise self.retry(exc=exc)
    return {"clave_acceso": clave_acceso, "generado": generado}


@celery_app.task(bind=True, name="rides.generar_historicos")
def generar_rides_historicos_task(self):
    """Arranca un recorrido por origen; cada uno avanza lote a lote por su cuenta."""
    for origen in ORIGENES:
        generar_rides_historicos_lote_task.delay(origen, 0)
    return {"origenes": list(ORIGENES)}


@celery_app.task(bind=True, name="rides.repasar_recientes")
def repasar_rides_recientes_task(self):
    """Recorre por origen solo los XML guardados en los ultimos dias y genera los RIDE que falten."""
    desde = (datetime.now() - timedelta(days=get_config().rides_repaso_dias)).isoformat(timespec="seconds")
    for origen in ORIGENES:
        generar_rides_historicos_lote_task.delay(origen, 0, desde)
    return {"origenes": list(ORIGENES), "desde": desde}


@celery_app.task(bind=True, name="rides.generar_historicos_lote")
def generar_rides_historicos_lote_task(self, origen: str, despues_de_id: int = 0, desde: str | None = None):
    """Genera los RIDE que falten en un lote y encola el siguiente (asi la cola nunca se llena de golpe).

    `desde` (fecha ISO) limita el recorrido a los XML guardados desde entonces; sin ella recorre todo el historico.
    """
    salida = container.generar_rides_historicos_use_case.execute(
        origen, despues_de_id, _TAMANO_LOTE, datetime.fromisoformat(desde) if desde else None
    )
    if not salida.terminado:
        generar_rides_historicos_lote_task.delay(origen, salida.ultimo_id, desde)
    return {
        "origen": origen,
        "desde": desde,
        "desde_id": despues_de_id,
        "hasta_id": salida.ultimo_id,
        "revisados": salida.revisados,
        "generados": salida.generados,
        "errores": salida.errores,
    }
