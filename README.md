# Emisión de comprobantes electrónicos — SRI Ecuador

API REST (Flask + Celery + PostgreSQL) para emitir los seis comprobantes electrónicos del SRI y administrar su
configuración: empresas emisoras, establecimientos, puntos de emisión con sus secuenciales, firma electrónica, logo y
catálogos del SRI.

- **Comprobantes:** factura, nota de crédito, nota de débito, liquidación de compra, comprobante de retención y guía
  de remisión.
- **Flujo completo:** recepción del documento → XML según los XSD del SRI → firma XAdES-BES con el `.p12` de la
  empresa → envío al web service de recepción → validación de la autorización → RIDE (PDF) → correo al comprador
  (XML + RIDE).
- **Emisión síncrona por pasos o asíncrona** (Celery), reproceso automático de comprobantes atascados y RIDE generados
  en segundo plano.
- **Reportes:** listado con filtros y totales, exportación a Excel.
- **Trazabilidad:** cada evento queda en la tabla `logs`, con la historia completa de cada clave de acceso.

## Arquitectura

Clean Architecture: las dependencias apuntan hacia adentro (`infrastructure → application → domain`).

```
src/
  domain/          entidades y value objects (comprobantes, empresa, establecimiento, punto de emisión, catálogos)
  application/     casos de uso y puertos (emision, empresas, establecimientos, puntos_emision, catalogos, logs, rides)
  infrastructure/  Flask (http/), Celery (tasks/), PostgreSQL e in-memory (persistence/), adaptadores: XML,
                   firma xmlsec, web services del SRI, PDF (WeasyPrint), SMTP, storage local o GCS, Excel
  composition/     config.py (variables de entorno) y container.py (composition root)
db/                esquema_emision.sql, catalogos_sri.sql y erd_emision.md (diagramas de las tablas)
templates/         plantillas de los RIDE (una por tipo) y del correo
context/schemas/   XSD oficiales del SRI (los usan las pruebas)
```

Detalle del flujo, los estados, los logs y las tareas programadas en [`docs/emision-y-logs.md`](docs/emision-y-logs.md).

## Puesta en marcha con Docker

Levanta la API (`:5000`), los workers `celery_default` y `celery_rides`, `celery_beat` y Redis. PostgreSQL es
**externo** por defecto; el compose solo lo incluye con el perfil `db-local`, pensado para desarrollo.

Producción, con la base en un servidor PostgreSQL propio o administrado (con respaldos):

```bash
createdb -h <host> -U <usuario> emision
psql -h <host> -U <usuario> -d emision -f db/esquema_emision.sql -f db/catalogos_sri.sql
cp .env.example .env          # DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD, MAIL_* y SRI_RUC_PROVEEDOR_FACTURACION
docker compose up -d --build
```

Desarrollo, con PostgreSQL en un contenedor (la base se crea sola en el primer arranque con los mismos `.sql`):

```bash
cp .env.example .env          # DB_HOST=postgres, DB_PORT=5432 y DB_PASSWORD
docker compose --profile db-local up -d --build
```

Los archivos (XML, firmas, logos, RIDE) quedan en el volumen `storage_data`, que también hay que respaldar; para usar
Google Cloud Storage o Alfresco (`FILE_STORAGE=alfresco` y las variables `ALFRESCO_*`) ver `.env.example`.

## Puesta en marcha sin Docker

Requisitos: Python 3.13, PostgreSQL, Redis y las librerías de sistema de WeasyPrint y xmlsec (ver `Dockerfile`).

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
createdb emision
psql -d emision -f db/esquema_emision.sql -f db/catalogos_sri.sql
cp .env.example .env
python -m src.main                                                                   # API
celery -A src.infrastructure.tasks.celery_app.celery_app worker -Q default,rides    # workers
celery -A src.infrastructure.tasks.celery_app.celery_app beat                        # tareas programadas
```

## Primeros pasos con la API

Todas las respuestas tienen la forma `{"status": "success", "data": …}` o `{"status": "error", "error": {"code", "message", …}}`.

```bash
# 1. Empresa emisora (firma_elec es obligatoria: se crea con un valor provisional y se reemplaza en el paso 2)
curl -X POST localhost:5000/api/empresas -H 'Content-Type: application/json' -d '{
  "id": null, "ruc": "1790011674001", "razon_social": "EMPRESA DEMO S.A.", "direccion_matriz": "Quito",
  "firma_elec": "pendiente", "logo": "no-logo.png", "obligado_contabilidad": "SI", "correo": "facturacion@demo.ec"}'

# 2. Firma electrónica (.p12 en base64). Se valida con la clave y se guarda su vencimiento. La clave solo se guarda
#    (cifrada) con "guardar_clave": true; ver "Clave de la firma guardada".
curl -X PUT localhost:5000/api/empresas/1790011674001/firma -H 'Content-Type: application/json' \
  -d "{\"contenido\": \"$(base64 -w0 firma.p12)\", \"clave\": \"<clave de la firma>\", \"guardar_clave\": false}"

# 3. Logo del RIDE (PNG o JPEG en base64, máx. 512 KB)
curl -X PUT localhost:5000/api/empresas/1790011674001/logo -H 'Content-Type: application/json' \
  -d "{\"contenido\": \"$(base64 -w0 logo.png)\"}"

# 4. Establecimiento y punto de emisión (con el siguiente secuencial de cada tipo y el ambiente: 1 pruebas, 2 producción)
curl -X POST localhost:5000/api/establecimientos -H 'Content-Type: application/json' \
  -d '{"id": null, "id_empresa": 1, "establecimiento": "001", "alias": "Matriz", "direccion": "Quito"}'
curl -X POST localhost:5000/api/puntos-emision -H 'Content-Type: application/json' -d '{
  "id": null, "id_establecimiento": 1, "punto_emision": "001", "ambiente": 1, "activo": true,
  "factura": 1, "nota_cred": 1, "nota_deb": 1, "comp_ret": 1, "liq_com": 1, "guia_rem": 1}'

# 5. Emitir (asíncrono): recibe, firma, envía, autoriza y envía el correo. clave_firma se puede omitir si la empresa
#    tiene la clave guardada.
curl -X POST localhost:5000/api/emitidos/facturas/emitir -H 'Content-Type: application/json' \
  -d '{"ruc": "1790011674001", "clave_firma": "<clave de la firma>", "facturas": [ { …factura… } ]}'
curl localhost:5000/api/emitidos/facturas/emitir/estado/<task_id>
```

El formato de cada comprobante en `recibir`/`emitir` está en los DTO de `src/application/emision/dtos/<tipo>/` y hay
ejemplos completos en `tests/helpers/emision_fixtures.py` (`factura_payload`, `nota_credito_payload`, …).

### Rutas

| Recurso | Rutas |
|---|---|
| Empresas | `POST /api/empresas` (crear o actualizar por RUC), `GET /api/empresas/listar`, `GET/DELETE /api/empresas/<id o ruc>`, `PUT /api/empresas/<ruc>/firma`, `DELETE /api/empresas/<ruc>/firma/clave`, `PUT /api/empresas/<ruc>/logo` |
| Establecimientos | `POST /api/establecimientos`, `GET /api/establecimientos/listar`, `GET /api/establecimientos/buscar`, `DELETE /api/establecimientos/eliminar` |
| Puntos de emisión | `POST /api/puntos-emision`, `GET /api/puntos-emision/listar`, `GET /api/puntos-emision/buscar`, `DELETE /api/puntos-emision/eliminar` |
| Catálogos del SRI | `GET/POST /api/catalogos/<catalogo>`, `GET/DELETE /api/catalogos/<catalogo>/<clave>` (`cat_formas_pago`, `cat_tarifa_iva`, `cat_retencion_renta`, …) |
| Comprobantes | `/api/emitidos/<facturas, notas-credito, notas-debito, liquidaciones, retenciones, guias-remision>/…` — ver [`docs/emision-y-logs.md`](docs/emision-y-logs.md) |
| Logs | `GET /api/logs`, `GET /api/logs/documento/<clave_acceso>`, `POST /api/logs/purgar` |

## Seguridad

La API **no trae autenticación**: está pensada para correr detrás de un gateway o proxy que la agregue, o para que se
registre un `before_request` propio en `src/infrastructure/http/flask_app.py`. No la exponga directamente a internet.

## Clave de la firma guardada

Por defecto la clave del `.p12` no se guarda y cada emisión debe enviarla en `clave_firma`. Opcionalmente se puede
guardar cifrada en la base (`empresas.firma_clave_cifrada`) para emitir sin enviarla:

1. Definir `FIRMA_CLAVE_KEY` en `.env` (ver `.env.example`; generarla con
   `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`). Sin ella,
   `"guardar_clave": true` responde 400 y todo lo demás funciona igual.
2. Subir la firma con `"guardar_clave": true`. Las respuestas de empresa muestran solo `firma_clave_guardada`.
3. Emitir sin `clave_firma`: se usa la guardada. Si se envía `clave_firma`, se usa la enviada.

Subir otra firma sin `"guardar_clave": true` borra la clave guardada (podría no abrir el `.p12` nuevo);
`DELETE /api/empresas/<ruc>/firma/clave` también la borra.

**Actualización de una base existente:** la columna `empresas.firma_clave_cifrada` se agrega sola al arrancar la API o
los workers si el usuario de la base tiene permiso de `ALTER TABLE`. Si no lo tiene, el arranque falla con un mensaje
claro: ejecutar antes `db/migraciones/2026-12-18-firma-clave-cifrada.sql` con un usuario con permisos.

La llave vive fuera de la base: quien tenga la base y la llave puede leer las claves, así que guárdela como un secreto
y respáldela. Si se pierde, hay que volver a subir las firmas con su clave. Para cambiarla:

1. `FIRMA_CLAVE_KEY=<nueva>,<vieja>` (la primera cifra; todas descifran) y reiniciar la API y los workers.
2. `python -m src.composition.rotar_claves_firma` (vuelve a cifrar todas las claves con la nueva).
3. Quitar la vieja de `FIRMA_CLAVE_KEY` y reiniciar.

## Personalización

- `templates/template-0X.html`: diseño del RIDE de cada tipo; `templates/template-mail.html`: correo al comprador.
- `media/logos/logo.png`: logo que aparece en el correo (reemplazarlo por el de quien opere el sistema).
- `SRI_RUC_PROVEEDOR_FACTURACION`: RUC del proveedor del software, que el SRI exige en la información adicional.
- `db/catalogos_sri.sql`: revisar que las tarifas y códigos sigan vigentes antes de producción.

## Pruebas

```bash
pytest                       # unitarias, aceptación y e2e (sin base de datos)
TEST_DB_NAME=emision_tmp TEST_DB_HOST=localhost TEST_DB_USER=… TEST_DB_PASSWORD=… pytest tests/integration
```
