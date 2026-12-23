# Storage de archivos en Alfresco — diseño

## Intención

Guardar en el Alfresco de la empresa **todos** los archivos que hoy maneja la API (XML enviados y autorizados, RIDE en
PDF, firmas `.p12` y logos), en lugar del disco del servidor. Se elige con `FILE_STORAGE=alfresco`, como hoy se eligen
`local` y `gcs`.

## Alcance

- **Sí:** un adaptador `AlfrescoFileStorage` que implementa el puerto `FileStorage` (`save_file`, `download_file`,
  `delete_file`, `exists`), su configuración por variables de entorno, el cableado en `container.py`, pruebas y
  documentación (`.env.example`, README).
- **No:** cambiar las rutas lógicas que guarda la base (`/emitidos/...`, `/firmas/...`, `/logos/...`), el resto del
  flujo de emisión, ni migrar archivos ya guardados en disco (producción recién arranca; si hiciera falta, un script
  aparte).
- **Anti-objetivo:** que una caída de Alfresco deje comprobantes a medias sin error claro. Cada fallo debe terminar en
  una excepción con el código HTTP y el `briefSummary` de Alfresco, que el flujo actual ya registra y reprocesa.

## Enfoques considerados

| Enfoque | Ventaja | Desventaja |
| --- | --- | --- |
| **A. API REST v1 (elegido)** | API oficial de Alfresco 26.1, errores claros, sin dependencias nuevas (`requests`) | Más llamadas HTTP por operación (buscar + subir) |
| B. CMIS | Sirve para Alfresco 4.x | Más pesado; innecesario con 26.1 |
| C. Montar WebDAV como carpeta y usar `local` | Casi sin código | Montajes que se cuelgan sin error; no apto para producción |

Se eligió A porque el Alfresco de la empresa es Community 26.1 (manual interno *Guía de consumo de la API REST de
Alfresco v1.0*).

## Diseño

**Configuración** (`.env`):

| Variable | Uso |
| --- | --- |
| `FILE_STORAGE=alfresco` | Activa el adaptador |
| `ALFRESCO_URL` | Base del servidor, p. ej. `http://192.170.100.78:8080` (el adaptador agrega `/alfresco/api/-default-/public/alfresco/versions/1`) |
| `ALFRESCO_USER`, `ALFRESCO_PASSWORD` | Usuario técnico con permiso de escritura solo sobre la carpeta raíz |
| `ALFRESCO_ROOT_NODE` | ID (UUID) de la carpeta raíz donde se guarda todo; también acepta `-my-`, `-root-` o `-shared-` |
| `ALFRESCO_TIMEOUT` | Segundos por llamada (por defecto 60) |

Si falta alguna variable con `FILE_STORAGE=alfresco`, el arranque falla con un mensaje claro (igual que `gcs`).

**Rutas:** la ruta lógica del sistema se usa tal cual como ruta relativa bajo `ALFRESCO_ROOT_NODE`
(`/firmas/<ruc>/<ruc>.p12` → `<raíz>/firmas/<ruc>/<ruc>.p12`). Así la base no cambia y en Alfresco las carpetas quedan
navegables por RUC y tipo. Se rechazan rutas vacías o con `..`, como en el storage local.

**Operaciones** (todas con autenticación Basic y sesión `requests` reutilizada):

- `exists` / buscar nodo: `GET /nodes/{raíz}?relativePath=<ruta>` → 200 existe, 404 no.
- `save_file`: si el archivo existe, `PUT /nodes/{id}/content` reemplaza el contenido (los XML se regeneran, la firma y
  el logo se reemplazan). Si no, `POST /nodes/{raíz}/children` multipart con `filedata`, `name` y `relativePath`
  (la carpeta del archivo), que crea las carpetas intermedias que falten. Si dos procesos crean el mismo archivo a la
  vez (409), se reintenta una vez como reemplazo.
- `download_file`: buscar nodo y `GET /nodes/{id}/content`; 404 → `None`. Devuelve el `File` en base64 con el MIME de
  Alfresco.
- `delete_file`: buscar nodo y `DELETE /nodes/{id}?permanent=true`; si no existe, `FileNotFoundError(ruta)`, como
  los storages local y GCS (quien borra ya lo atrapa, p. ej. `ride_builder`).

**Errores:** 401, 403, 5xx, timeouts y errores de red → excepción de infraestructura con el código y el
`briefSummary`/`logId` de Alfresco. Nunca se registran credenciales ni contenidos.

**Pruebas:** unitarias del adaptador con respuestas HTTP simuladas (`responses` o un fake de sesión): crear, reemplazar,
descargar, no existe, borrar, 409 concurrente, 401/5xx, rutas inválidas. Una prueba de integración opcional contra el
Alfresco de pruebas, que se salta si no están las variables `ALFRESCO_*`.

## Decisiones del implementador

- Reemplazo con `PUT /content` y carpetas con `relativePath` son de la API REST v1 estándar, no del manual interno:
  confirmarlos contra el servidor de pruebas antes de cerrar.
- Sin caché de IDs de nodo en la primera versión (una búsqueda por operación); agregarla solo si la latencia molesta.

## Pendiente del usuario (configuración, no diseño)

- URL de Alfresco de **producción** y si usa HTTPS (el manual recomienda HTTPS: Basic viaja sin cifrar).
- Usuario técnico y el ID de la carpeta raíz, con permisos restringidos (guarda las firmas `.p12`).
- Que el servidor de la API (192.170.100.99) llegue al puerto de Alfresco.
