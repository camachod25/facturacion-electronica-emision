# Storage en Alfresco Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Con `FILE_STORAGE=alfresco`, guardar, descargar, consultar y borrar todos los archivos de la API (XML, RIDE, firmas, logos) en Alfresco Community 26.1 por su API REST v1.

**Architecture:** Un adaptador nuevo `AlfrescoFileStorage` implementa el puerto existente `FileStorage`; la ruta lógica del sistema (`/emitidos/...`, `/firmas/...`, `/logos/...`) se usa como ruta relativa bajo una carpeta raíz configurada. `container._build_file_storage` lo construye a partir de variables `ALFRESCO_*` leídas en `AppConfig`. Nada más del sistema cambia.

**Tech Stack:** Python 3.13, `requests` (ya en `requirements.txt`), pytest. Sin dependencias nuevas: las pruebas usan una sesión HTTP falsa inyectada.

**Spec:** `docs/superpowers/specs/2026-12-23-storage-alfresco-design.md`

## Global Constraints

- Base de la API: `ALFRESCO_URL` + `/alfresco/api/-default-/public/alfresco/versions/1` (quitar `/` final de la URL).
- Autenticación Basic con `ALFRESCO_USER` / `ALFRESCO_PASSWORD`; la clave nunca aparece en mensajes de error, `details` ni logs.
- `ALFRESCO_ROOT_NODE`: UUID de la carpeta raíz, o los alias `-my-`, `-root-`, `-shared-`.
- `ALFRESCO_TIMEOUT`: segundos por llamada, por defecto `60`.
- Rutas lógicas sin cambios en la base de datos; se rechazan vacías o con segmentos `..` (`DomainValidationError`).
- Errores de Alfresco → `ExternalServiceError` (código HTTP + `briefSummary` + `logId` en el mensaje/`details`); timeouts → `InfrastructureTimeoutError`. Ambos en `src/infrastructure/errors/infrastructure_errors.py`.
- Borrar un archivo inexistente → `FileNotFoundError(ruta)` de `src/domain/errors/domain_errors.py`, como local y GCS.
- Rama: `feat/storage-alfresco`. Commits terminan con `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

- Alfresco caído o 5xx al **descargar**: debe lanzar error, nunca devolver `None` (el sistema lo tomaría como "archivo no existe" y regeneraría o fallaría en silencio) → `test_descarga_con_error_del_servidor_lanza`.
- Guardar un archivo que ya existe (XML regenerado, firma o logo nuevos): debe reemplazar el contenido del mismo nodo, no crear `archivo-1.xml` → `test_guardar_existente_reemplaza_contenido`.
- Dos procesos creando el mismo archivo a la vez (409): debe terminar reemplazando, no fallar → `test_crear_con_conflicto_reintenta_como_reemplazo`.
- Credenciales incorrectas o sin permiso (401/403): error claro sin la clave en el texto → `test_error_401_no_expone_la_clave`.
- Ruta con `..` o vacía: rechazada antes de llamar a Alfresco → `test_rutas_invalidas_se_rechazan`.

---

### Task 1: Adaptador `AlfrescoFileStorage`

**Files:**
- Create: `src/infrastructure/adapters/storage/alfresco_storage.py`
- Test: `tests/unit/infrastructure/test_alfresco_storage.py`
- Add (ya escrito): `docs/superpowers/specs/2026-12-23-storage-alfresco-design.md`, este plan

**Interfaces:**
- Produces:
  - `AlfrescoStorageConfig(url: str, user: str, password: str, root_node: str, timeout: float = 60.0)` — `@dataclass(frozen=True)`.
  - `AlfrescoFileStorage(config: AlfrescoStorageConfig, session: requests.Session | None = None)` — subclase de `FileStorage`; `session=None` crea una `requests.Session` con `auth=(user, password)`.
  - Métodos del puerto: `save_file(b64, ruta, mime_type) -> None`, `download_file(ruta) -> File | None`, `delete_file(ruta) -> None`, `exists(ruta) -> bool`.

- [ ] **Step 1: Crear la rama y escribir las pruebas que fallan**

`git switch -c feat/storage-alfresco`. En el archivo de pruebas, un `FakeSession` con método `request(method, url, **kwargs)` que guarda cada llamada `(method, url, kwargs)` y devuelve respuestas encoladas por `(method, sufijo_de_url)`; cada respuesta falsa tiene `status_code`, `content`, `headers`, `json()`. El adaptador debe llamar solo a `session.request(...)` (no `get`/`post`), para que un solo fake sirva. Config de prueba: `url="http://alf:8080"`, `root_node="RAIZ"`, `user="u"`, `password="secreta"`. Pruebas (`@pytest.mark.unit`), con `BASE = "http://alf:8080/alfresco/api/-default-/public/alfresco/versions/1"`:

```python
def test_guardar_nuevo_crea_con_relative_path():
    # GET {BASE}/nodes/RAIZ ?relativePath=firmas/1790011674001/1790011674001.p12 -> 404
    # POST {BASE}/nodes/RAIZ/children -> 201 {"entry": {"id": "N1"}}
    storage.save_file(b64(b"p12"), "/firmas/1790011674001/1790011674001.p12", "application/x-pkcs12")
    post = llamada("POST")
    assert post.kwargs["data"] == {"name": "1790011674001.p12", "relativePath": "firmas/1790011674001", "nodeType": "cm:content"}
    assert post.kwargs["files"]["filedata"] == ("1790011674001.p12", b"p12", "application/x-pkcs12")

def test_guardar_existente_reemplaza_contenido():
    # GET relativePath -> 200 {"entry": {"id": "N1", "isFile": true}}; PUT {BASE}/nodes/N1/content -> 200
    storage.save_file(b64(b"<v2/>"), "/emitidos/1790011674001/facturas/enviadas/c.xml", "application/xml")
    put = llamada("PUT")
    assert put.url == f"{BASE}/nodes/N1/content" and put.kwargs["data"] == b"<v2/>"
    assert put.kwargs["headers"]["Content-Type"] == "application/xml"
    assert not hay_llamada("POST")

def test_crear_con_conflicto_reintenta_como_reemplazo():
    # GET -> 404; POST -> 409; GET -> 200 {"entry": {"id": "N7"}}; PUT nodes/N7/content -> 200
    storage.save_file(b64(b"x"), "/logos/1790011674001/logo.png", "image/png")
    assert llamada("PUT").url == f"{BASE}/nodes/N7/content"

def test_guardar_en_la_raiz_no_envia_relative_path():
    # ruta "/a.xml": el POST no lleva "relativePath" en data

def test_descarga_devuelve_file():
    # GET relativePath -> 200 {"entry": {"id": "N1", "name": "c.xml", "content": {"mimeType": "application/xml"}}}
    # GET {BASE}/nodes/N1/content -> 200 content=b"<xml/>"
    archivo = storage.download_file("/emitidos/1790011674001/facturas/autorizadas/c_aut.xml")
    assert archivo.ruta == "/emitidos/1790011674001/facturas/autorizadas/c_aut.xml"
    assert archivo.nombre == "c_aut.xml" and archivo.mime_type == "application/xml"
    assert base64.b64decode(archivo.b64) == b"<xml/>"

def test_descarga_inexistente_devuelve_none():          # GET relativePath -> 404  => None
def test_descarga_con_error_del_servidor_lanza():       # GET relativePath -> 500 {"error": {"briefSummary": "caido", "logId": "L1"}}
    # pytest.raises(ExternalServiceError); "500" y "caido" en str(e); e.details["logId"] == "L1"
def test_timeout_lanza_infrastructure_timeout():       # session.request lanza requests.Timeout => InfrastructureTimeoutError
def test_sin_conexion_lanza_external_service_error():  # requests.ConnectionError => ExternalServiceError
def test_exists():                                     # 200 => True; 404 => False; ruta "" => False sin llamar a Alfresco
def test_borrar_existente():                           # GET -> 200 id N1; DELETE {BASE}/nodes/N1 con params {"permanent": "true"}
def test_borrar_inexistente_lanza_file_not_found():    # GET -> 404 => FileNotFoundError
def test_error_401_no_expone_la_clave():               # GET -> 401; "secreta" not in str(e) ni en repr(e.details)
def test_rutas_invalidas_se_rechazan():
    for ruta in ["", "   ", "/../x.xml", "/firmas/../../x", "/a/./../b"]:
        with pytest.raises(DomainValidationError): storage.save_file(b64(b"x"), ruta, "text/plain")
    assert fake.llamadas == []
def test_url_con_barra_final():                        # url="http://alf:8080/" => mismas URLs que sin barra
```

- [ ] **Step 2: Correr las pruebas y verificar que fallan**

Run: `pytest tests/unit/infrastructure/test_alfresco_storage.py -q`
Expected: FAIL con `ModuleNotFoundError: ... alfresco_storage`

- [ ] **Step 3: Implementar `AlfrescoFileStorage` en `src/infrastructure/adapters/storage/alfresco_storage.py`**

Helpers privados: `_relativa(ruta) -> str` (strip, quitar `/` inicial, rechazar vacía o cualquier segmento `..`), `_buscar(ruta) -> dict | None` (`GET nodes/{root}` con `params={"relativePath": rel}`; 200 → `entry`, 404 → `None`, otro → error), `_llamar(method, url, ok: tuple[int, ...], **kwargs)` (agrega `timeout`, traduce `requests.Timeout` / `requests.RequestException` y estados fuera de `ok` a los errores de Global Constraints; extrae `briefSummary` y `logId` del JSON de error si existe; `details={"status", "logId", "operacion", "ruta"}`). Crear: `POST nodes/{root}/children` con `files={"filedata": (nombre, bytes, mime)}` y `data` del test (sin `relativePath` si la carpeta es vacía), aceptar `201`; si `409`, volver a buscar y reemplazar. Reemplazar: `PUT nodes/{id}/content` con `data=bytes`, `headers={"Content-Type": mime}`, aceptar `200`. Descargar: MIME de `entry.content.mimeType`, si falta el de la respuesta, si falta `application/octet-stream`. Borrar: `DELETE nodes/{id}` con `params={"permanent": "true"}`, aceptar `204`/`200`. Docstring de clase en español como `LocalFileStorage`.

- [ ] **Step 4: Correr las pruebas y verificar que pasan**

Run: `pytest tests/unit/infrastructure/test_alfresco_storage.py -q`
Expected: todas PASS

- [ ] **Step 5: Commit**

```bash
git add src/infrastructure/adapters/storage/alfresco_storage.py tests/unit/infrastructure/test_alfresco_storage.py docs/superpowers/specs/2026-12-23-storage-alfresco-design.md docs/superpowers/plans/2026-12-23-storage-alfresco.md
git commit -m "feat: adaptador de storage para Alfresco (API REST v1)"
```

### Task 2: Configuración y `FILE_STORAGE=alfresco`

**Files:**
- Modify: `src/composition/config.py` (campos de `AppConfig` y `from_env`)
- Modify: `src/composition/container.py:358-376` (`_build_file_storage`)
- Modify: `.env.example` (bloque de storage), `README.md` (sección "Puesta en marcha con Docker", párrafo de archivos)
- Test: `tests/unit/test_composition_file_storage.py`

**Interfaces:**
- Consumes: `AlfrescoStorageConfig`, `AlfrescoFileStorage` (Task 1).
- Produces: `AppConfig.alfresco_url: str | None`, `alfresco_user: str | None`, `alfresco_password: str | None`, `alfresco_root_node: str | None`, `alfresco_timeout: float = 60.0` — todos con valor por defecto, al final del dataclass, para no romper quien construye `AppConfig` a mano.

- [ ] **Step 1: Escribir las pruebas que fallan**

Patrón de `tests/unit/test_composition_consulta_documentos.py`: `monkeypatch.setenv(...)`, `get_config.cache_clear()` antes y en `finally`; `monkeypatch.chdir(tmp_path)` para que no se lea el `.env` del repo.

```python
def test_alfresco_completo_construye_el_adaptador():
    # FILE_STORAGE=alfresco, ALFRESCO_URL=http://alf:8080, ALFRESCO_USER=u, ALFRESCO_PASSWORD=p, ALFRESCO_ROOT_NODE=RAIZ, ALFRESCO_TIMEOUT=15
    storage = _build_file_storage("alfresco")
    assert isinstance(storage, AlfrescoFileStorage)
    assert storage.config == AlfrescoStorageConfig("http://alf:8080", "u", "p", "RAIZ", 15.0)

def test_alfresco_sin_variables_nombra_las_que_faltan():
    # solo FILE_STORAGE=alfresco y ALFRESCO_URL
    with pytest.raises(DomainValidationError) as e: _build_file_storage("alfresco")
    for v in ("ALFRESCO_USER", "ALFRESCO_PASSWORD", "ALFRESCO_ROOT_NODE"): assert v in str(e.value)
    assert "ALFRESCO_URL" not in str(e.value)

def test_storage_desconocido_menciona_alfresco():
    with pytest.raises(ValueError, match="alfresco"): _build_file_storage("s3")
```

(`AlfrescoFileStorage` expone su config como atributo público `config`; si Task 1 la guardó con otro nombre, renombrarla aquí a `config`.)

- [ ] **Step 2: Correr y verificar que fallan**

Run: `pytest tests/unit/test_composition_file_storage.py -q`
Expected: FAIL (`alfresco` cae en `ValueError` / falta `alfresco_url` en `AppConfig`)

- [ ] **Step 3: Implementar**

`from_env`: leer las cinco variables (`ALFRESCO_TIMEOUT` con `float(os.getenv("ALFRESCO_TIMEOUT", "60"))`; strings vacíos o solo espacios → `None`). `_build_file_storage`: rama `"alfresco"` que junta las variables faltantes y lanza `DomainValidationError(f"Faltan variables de Alfresco: {', '.join(faltantes)}")`; mensaje final `"FILE_STORAGE invalido. Usa 'local', 'gcs' o 'alfresco'."`. `.env.example`: agregar `alfresco` a la lista de opciones de `FILE_STORAGE` y las cinco variables comentadas con su uso (raíz = UUID de la carpeta, usuario con permiso solo sobre ella porque guarda las firmas, HTTPS recomendado). README: una línea junto a la mención de GCS: para Alfresco ver `FILE_STORAGE=alfresco` en `.env.example`.

- [ ] **Step 4: Correr toda la suite**

Run: `pytest -q`
Expected: todo PASS (las pruebas previas no cambian)

- [ ] **Step 5: Commit**

```bash
git add src/composition/config.py src/composition/container.py .env.example README.md tests/unit/test_composition_file_storage.py
git commit -m "feat: FILE_STORAGE=alfresco con variables ALFRESCO_*"
```

### Task 3: Prueba contra el Alfresco de pruebas

**Files:**
- Test: `tests/integration/test_alfresco_storage_real.py`

**Interfaces:**
- Consumes: `AlfrescoFileStorage`, `AlfrescoStorageConfig` (Task 1).

- [ ] **Step 1: Escribir la prueba de integración**

`pytest.mark.skipif` si falta cualquiera de `ALFRESCO_URL`, `ALFRESCO_USER`, `ALFRESCO_PASSWORD`, `ALFRESCO_ROOT_NODE` en el entorno. Usa una ruta única `/pruebas-api/<uuid4>/sub/a.xml`:

```python
def test_ciclo_completo_contra_alfresco():
    storage.save_file(b64(b"<v1/>"), ruta, "application/xml")       # crea carpetas intermedias (relativePath)
    storage.save_file(b64(b"<v2/>"), ruta, "application/xml")       # reemplaza (PUT /content)
    assert base64.b64decode(storage.download_file(ruta).b64) == b"<v2/>"
    assert storage.exists(ruta)
    storage.delete_file(ruta)
    assert storage.download_file(ruta) is None
```

Limpieza: borrar la carpeta `/pruebas-api/<uuid4>` al final con el `session` del adaptador (`DELETE nodes/{id}?permanent=true` tras buscarla), en un `finally`.

- [ ] **Step 2: Verificar que se salta sin credenciales**

Run: `pytest tests/integration/test_alfresco_storage_real.py -q`
Expected: `1 skipped`

- [ ] **Step 3: Correrla contra el Alfresco de pruebas (con credenciales del usuario, solo en su entorno)**

Run: `ALFRESCO_URL=http://192.170.100.78:8080 ALFRESCO_USER=... ALFRESCO_PASSWORD=... ALFRESCO_ROOT_NODE=-my- pytest tests/integration/test_alfresco_storage_real.py -q`
Expected: `1 passed`. Si falla en el reemplazo o en `relativePath`, corregir el adaptador (Task 1) y su prueba unitaria antes de seguir.

- [ ] **Step 4: Commit**

```bash
git add tests/integration/test_alfresco_storage_real.py
git commit -m "test: ciclo completo del storage contra un Alfresco real (opcional)"
```
