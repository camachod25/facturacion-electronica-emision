# Emisión de comprobantes y registro de actividad (logs)

## Tipos de comprobante

Todos comparten el mismo flujo y las mismas rutas bajo `/api/emitidos/<tipo>/…`:

| Tipo | URL | Clave de la lista en `recibir` | Contador en `puntos_emision` |
|---|---|---|---|
| Factura | `facturas` | `facturas` | `factura` |
| Nota de crédito | `notas-credito` | `notas_credito` | `nota_cred` |
| Nota de débito | `notas-debito` | `notas_debito` | `nota_deb` |
| Liquidación de compra | `liquidaciones` | `liquidaciones` | `liq_com` |
| Comprobante de retención | `retenciones` | `retenciones` | `comp_ret` |
| Guía de remisión | `guias-remision` | `guias_remision` (también `guias`) | `guia_rem` |

Acciones (todas `POST` con `{"ruc": "<RUC de la empresa emisora>"}` salvo indicación):
`recibir`, `crear-xml` (`clave_firma`), `enviar-sri`, `validar-sri`, `emitir` (asíncrono, 202 + `task_id`),
`GET emitir/estado/<task_id>`, `consultar-emitidas`, `consolidar` / `anular` (`clave_acceso`),
`enviar-email` (`clave_acceso`, `para` opcionales), `GET xml` / `GET ride` (`clave_acceso`),
`GET listar` / `GET exportar` (filtros: `ruc`, `emitido_a` (`destinatario` en guías), `fecha_desde`, `fecha_hasta`,
`estab`, `pto_emi`, `secuencial`, `clave_acceso`, `estado` (repetible), `ambiente`, `page`).

`clave_firma` (en `crear-xml`, `emitir` y al avanzar un documento `PENDIENTE`) es opcional si la empresa tiene la clave
guardada (`PUT /api/empresas/<ruc>/firma` con `"guardar_clave": true`): sin ella se usa la guardada, y si se envía
tiene prioridad. Sin ninguna de las dos la respuesta es 400 "Se necesita la contraseña de la firma.". La clave guardada
no viaja en el payload de Celery: el worker la descifra con `FIRMA_CLAVE_KEY`.

La empresa se identifica siempre por su RUC. En `listar` y `exportar`, sin `ruc` se consultan todas las empresas
(`exportar` exige un rango de fechas de máximo 100 días).

Estados: `PENDIENTE → XML_GENERADO → RECIBIDA | DEVUELTA → AUTORIZADO | NO AUTORIZADO`. `ANULADO` es solo local.

Agregar un tipo nuevo = una entrada en `src/application/emision/specs.py` (+ su DTO, generador XML y repositorio)
y una línea en `Container.build()`; las rutas, la tarea de Celery y los logs salen del registro.

## Logs en base de datos

Tabla `logs`. Cada evento guarda: `tipo` (nivel), `fecha`, `mensaje`, `modulo`, `funcion`, `traceback`, y para
trazabilidad: `evento` (código estable, p. ej. `factura.sri.devuelta`), `clave_acceso`, `id_empresa`, `referencia`
(id del request o de la tarea de Celery) y `contexto` (JSON).

- Nivel mínimo guardado: `LOG_DB_LEVEL` (`debug|info|warning|error|critical`, por defecto `info`).
  Con `debug` también se guarda cada request HTTP exitoso. Los warning/error siempre quedan (4xx → warning, 5xx → error).
- Cada request recibe `X-Request-ID` (se respeta el que envíe el cliente) y cada tarea de Celery usa su `task_id`:
  filtrando por `referencia` se ve todo lo que pasó en esa ejecución.
- Nunca se registran claves, contraseñas ni cuerpos de request.
- Un fallo al guardar un log no afecta la operación: se emite por el logging estándar de Python.

Consulta:

- `GET /api/logs` — filtros: `tipo`, `nivel_minimo`, `fecha`, `desde`, `hasta`, `modulo`, `evento` (prefijo, p. ej. `factura.`),
  `clave_acceso`, `id_empresa`, `referencia`, `texto`, `orden=asc`, `page` (50 por página).
- `GET /api/logs/documento/<clave_acceso>` — historia completa de un documento, en orden cronológico.
- `POST /api/logs/purgar` — `{"dias": 90, "nivel_maximo": "info"}` elimina logs anteriores.

Eventos por módulo: `factura|nota_credito|nota_debito|liquidacion|retencion|guia_remision` →
`.recibida`, `.recibir.error`, `.xml.generado`, `.xml.error`, `.sri.enviada`, `.sri.devuelta`, `.sri.envio_error`,
`.sri.autorizada`, `.sri.no_autorizada`, `.sri.autorizacion_error`, `.correo.enviado`, `.correo.error`,
`.consolidada`, `.anulada`, `.emision.inicio|fin|paso_fallido` (más los `*.fin` / `*.fallo` por lote);
`empresa.firma_actualizada`, `empresa.logo_actualizado`; `http.request`; `task.inicio|fin|fallo`.

## Purga de logs

Tarea `logs.purgar` (Celery beat, servicio `celery_beat`, a las `LOG_PURGE_HOUR`, zona America/Guayaquil): borra niveles
≤ info con más de `LOG_RETENTION_DAYS` (30) y el resto con más de `LOG_RETENTION_DAYS_ERRORS` (180). También
`POST /api/logs/purgar`.

## Reproceso automático de comprobantes atascados

Tarea `emision.reprocesar_pendientes` (Celery beat, servicio `celery_beat`, cada hora al minuto 15): recorre **todas** las
empresas y encola una tarea `emision.reprocesar_empresa` por RUC. Para cada tipo de comprobante retoma lo que quedó a
medio camino:

1. `XML_GENERADO` → enviar al SRI (queda `RECIBIDA` o `DEVUELTA`).
2. `RECIBIDA` / `DEVUELTA` → validar la autorización en el SRI.
3. `AUTORIZADO` con consolidación `P` y sin `correo_enviado` → enviar el correo (XML + RIDE).

No recibe, no genera ni firma XML (necesita la clave de firma, que solo tiene quien llama) y no consolida. Un fallo en
un paso, tipo o empresa no detiene a los demás. Eventos de log: los de siempre (`*.sri.*`, `*.correo.*`) más
`<tipo>.reproceso.paso_fallido`.

`correo_enviado` se rellena cada vez que se envía un correo, también desde `emitir` y `enviar-email`.
`enviar-email` sin `clave_acceso` solo envía los que aún no tienen marca; con `clave_acceso` siempre reenvía.

## RIDE en segundo plano

Los RIDE (PDF) se guardan en el storage junto al XML autorizado. Se generan en la cola `rides` (servicio
`celery_rides`): al enviar el correo, o encolados si el comprobante no tiene correo. La tarea programada
`rides.repasar_recientes` (cada `RIDES_REPASO_CADA_HORAS`) genera los que falten de los últimos `RIDES_REPASO_DIAS`.
Para generar los de todo el histórico, una vez:

```
celery -A src.infrastructure.tasks.celery_app.celery_app call rides.generar_historicos
```

## Pruebas

- `pytest` — unitarias, aceptación y e2e (no tocan ninguna base de datos).
- Contra Postgres real (la base se vacía en cada test, por eso su nombre debe contener `test` o `tmp`):
  crear una base con `db/esquema_emision.sql` + `db/catalogos_sri.sql` y ejecutar
  `TEST_DB_NAME=sf_tmp TEST_DB_HOST=… TEST_DB_USER=… TEST_DB_PASSWORD=… pytest tests/integration`.
- Los XML generados se validan contra los XSD del SRI de `context/schemas` (ver `tests/helpers/emision_tipos.py`).
