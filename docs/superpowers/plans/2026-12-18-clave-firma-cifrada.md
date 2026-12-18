# Clave de la firma cifrada en la base — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Opción de guardar la clave del `.p12` cifrada con Fernet en `empresas.firma_clave_cifrada`, para emitir sin enviar `clave_firma`.

**Architecture:** Un puerto `CifradorClaves` (application) con adaptador Fernet (infrastructure) y un cifrador deshabilitado cuando no hay llave. La columna nueva se escribe solo por un método dedicado del repositorio (`guardar_clave_firma`), nunca por el upsert general. `CreateXMLDocumentosUseCase` resuelve la clave: la enviada, o la guardada descifrada.

**Tech Stack:** Python 3.13, Flask, Celery, psycopg2, `cryptography` (Fernet/MultiFernet, ya instalada), pytest.

**Spec:** `docs/superpowers/specs/2026-12-18-clave-firma-cifrada-design.md`

## Global Constraints

- El `.p12` sigue en el storage (`/firmas/<ruc>/<ruc>.p12`); no se cambia su manejo.
- Variable de entorno: `FIRMA_CLAVE_KEY` — una o varias llaves Fernet separadas por coma; la primera cifra, todas descifran.
- Columna: `empresas.firma_clave_cifrada text` (NULL = sin clave guardada).
- Body de `PUT /api/empresas/<ruc>/firma`: `guardar_clave` opcional, booleano, por defecto `false`.
- Nuevo endpoint: `DELETE /api/empresas/<ruc>/firma/clave`.
- Respuestas de empresa: `firma_clave_guardada: bool`; nunca la clave ni el texto cifrado.
- La clave (en claro o cifrada) jamás aparece en logs, mensajes de error, respuestas ni en el payload Celery si el cliente no la envió.
- Mensajes exactos:
  - `"No está configurada FIRMA_CLAVE_KEY: no se puede guardar la clave de la firma"`
  - `"guardar_clave debe ser true o false."`
  - `"Se necesita la contraseña de la firma."` (ya existe en `avanzar_documento.py`)
  - `"La clave guardada de la firma no se puede descifrar; vuelva a subir la firma"`
- Eventos de log: `empresa.firma_actualizada` agrega `contexto["clave_guardada"]: bool`; nuevo `empresa.firma_clave_eliminada`.
- Sin dependencias nuevas.

## Review Focus

1. **Upsert general de empresa (POST /api/empresas) sobre una empresa con clave guardada** → la clave sigue guardada (PG e in-memory). Test en Task 2.
2. **Subir un `.p12` nuevo sin `guardar_clave`** → la clave anterior se borra. Test en Task 3.
3. **`FIRMA_CLAVE_KEY` cambiada (la llave vieja ya no está)** → al emitir sin `clave_firma`, error claro sin detalles ni traza de la clave. Test en Task 4.
4. **`clave_firma` enviada y también hay clave guardada** → se usa la enviada. Test en Task 4.
5. **`FIRMA_CLAVE_KEY` con un valor inválido** → falla el arranque con mensaje que no repite la llave. Test en Task 1.

---

### Task 1: Cifrador de claves (puerto, Fernet, deshabilitado, config)

**Files:**
- Create: `src/application/empresas/ports/cifrador_claves.py`
- Create: `src/infrastructure/adapters/cifrado/__init__.py`, `src/infrastructure/adapters/cifrado/fernet_cifrador.py`
- Modify: `src/composition/config.py` (campo `firma_clave_keys`)
- Modify: `.env.example` (documentar `FIRMA_CLAVE_KEY`)
- Test: `tests/unit/infrastructure/adapters/test_fernet_cifrador.py`

**Interfaces:**
- Produces:
  - `class ClaveNoDescifrableError(DomainValidationError)` — mensaje fijo `"La clave guardada de la firma no se puede descifrar; vuelva a subir la firma"`.
  - `class CifradorClaves(ABC)`: `habilitado: bool` (property), `cifrar(texto: str) -> str`, `descifrar(token: str) -> str` (lanza `ClaveNoDescifrableError`).
  - `class CifradorDeshabilitado(CifradorClaves)`: `habilitado = False`; `cifrar` lanza `DomainValidationError("No está configurada FIRMA_CLAVE_KEY: no se puede guardar la clave de la firma")`; `descifrar` lanza `ClaveNoDescifrableError`.
  - `class FernetCifradorClaves(CifradorClaves)`: `__init__(self, llaves: Sequence[str])`, usa `MultiFernet`; llaves vacías o inválidas → `ValueError("FIRMA_CLAVE_KEY no contiene llaves Fernet válidas")`.
  - `AppConfig.firma_clave_keys: tuple[str, ...] = ()` — de `FIRMA_CLAVE_KEY`, split por coma, strip, vacíos descartados.

- [ ] **Step 1: Write the failing tests**

```python
LLAVE_A, LLAVE_B = Fernet.generate_key().decode(), Fernet.generate_key().decode()

def test_cifra_y_descifra_ida_y_vuelta():
    c = FernetCifradorClaves([LLAVE_A])
    token = c.cifrar("clave-123")
    assert token != "clave-123" and "clave-123" not in token
    assert c.descifrar(token) == "clave-123" and c.habilitado

def test_llave_vieja_en_segundo_lugar_sigue_descifrando():
    token = FernetCifradorClaves([LLAVE_A]).cifrar("x")
    assert FernetCifradorClaves([LLAVE_B, LLAVE_A]).descifrar(token) == "x"

def test_token_de_otra_llave_lanza_error_sin_detalles():
    token = FernetCifradorClaves([LLAVE_A]).cifrar("x")
    with pytest.raises(ClaveNoDescifrableError) as e:
        FernetCifradorClaves([LLAVE_B]).descifrar(token)
    assert str(e.value) == "La clave guardada de la firma no se puede descifrar; vuelva a subir la firma"
    assert e.value.__cause__ is None

def test_llave_invalida_falla_sin_repetirla():
    with pytest.raises(ValueError) as e:
        FernetCifradorClaves(["no-es-una-llave"])
    assert "no-es-una-llave" not in str(e.value)

def test_sin_llaves_falla():
    with pytest.raises(ValueError):
        FernetCifradorClaves([])

def test_deshabilitado():
    c = CifradorDeshabilitado()
    assert not c.habilitado
    with pytest.raises(DomainValidationError, match="FIRMA_CLAVE_KEY"):
        c.cifrar("x")

def test_config_separa_llaves(monkeypatch):
    monkeypatch.setenv("FIRMA_CLAVE_KEY", f" {LLAVE_A} ,{LLAVE_B},")
    assert AppConfig.from_env().firma_clave_keys == (LLAVE_A, LLAVE_B)
```

- [ ] **Step 2: Run to verify they fail**

Run: `pytest tests/unit/infrastructure/adapters/test_fernet_cifrador.py -v`
Expected: FAIL (ImportError).

- [ ] **Step 3: Implement** the port module, the adapter, and the config field as in Interfaces. Use `raise ... from None` so `InvalidToken` is not chained. In `.env.example` add `FIRMA_CLAVE_KEY=` with comments: optional; without it `guardar_clave` is rejected; generate with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`; to rotate put the new key first and keep the old one after a comma until `rotar_claves_firma` has run (Task 5).

- [ ] **Step 4: Run to verify they pass**

Run: `pytest tests/unit/infrastructure/adapters/test_fernet_cifrador.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/application/empresas/ports/cifrador_claves.py src/infrastructure/adapters/cifrado src/composition/config.py .env.example tests/unit/infrastructure/adapters/test_fernet_cifrador.py
git commit -m "feat: cifrador Fernet para la clave de la firma electronica"
```

---

### Task 2: Persistencia de la clave cifrada

**Files:**
- Modify: `src/domain/empresas/entities/empresa.py` (campo `firma_clave_cifrada`)
- Modify: `src/application/empresas/ports/empresas_repository.py` (método `guardar_clave_firma`)
- Modify: `src/infrastructure/persistence/db/pg_repository.py` (`PgEmpresasRepository`)
- Modify: `src/infrastructure/persistence/in_memory/in_memory_repository.py` (`InMemoryEmpresasRepository`)
- Modify: `src/application/empresas/dtos/get_empresas_dto.py`, `src/application/empresas/dtos/list_empresas_dto.py` (`firma_clave_guardada`)
- Modify: `db/esquema_emision.sql` (columna en `CREATE TABLE public.empresas`)
- Create: `db/migraciones/2026-12-18-firma-clave-cifrada.sql`
- Test: `tests/unit/application/test_empresas_clave_firma_repo.py`, `tests/integration/test_pg_empresas_clave_firma.py`

**Interfaces:**
- Produces:
  - `Empresa.firma_clave_cifrada: str | None = None` (último campo; validado como `str` no vacío o `None`).
  - `EmpresasRepository.guardar_clave_firma(self, id: int, clave_cifrada: str | None) -> None` (abstracto; `EntityNotFoundError("Empresa", id)` si no existe).
  - `GetEmpresaOutput.firma_clave_guardada: bool = False` y lo mismo en el ítem de listado; se calcula como `empresa.firma_clave_cifrada is not None`.

- [ ] **Step 1: Write the failing tests** (in-memory; the same assertions in the PG integration file using the `CONFIG` fixture from `tests/integration/conftest.py`)

```python
def test_guardar_y_leer_clave_cifrada(repo, empresa):
    repo.guardar_clave_firma(empresa.id, "gAAAA-token")
    assert repo.obtener(ruc=str(empresa.ruc)).firma_clave_cifrada == "gAAAA-token"

def test_upsert_general_no_borra_la_clave(repo, empresa):
    repo.guardar_clave_firma(empresa.id, "gAAAA-token")
    repo.upsert(replace(empresa, firma_clave_cifrada=None, telefono=TelefonoEmpresa("022999999")))
    assert repo.obtener(ruc=str(empresa.ruc)).firma_clave_cifrada == "gAAAA-token"

def test_guardar_none_borra(repo, empresa):
    repo.guardar_clave_firma(empresa.id, "gAAAA-token")
    repo.guardar_clave_firma(empresa.id, None)
    assert repo.obtener(ruc=str(empresa.ruc)).firma_clave_cifrada is None

def test_empresa_inexistente(repo):
    with pytest.raises(EntityNotFoundError):
        repo.guardar_clave_firma(9999, "x")

def test_dto_expone_solo_bandera(empresa):
    out = GetEmpresaOutput.from_domain(replace(empresa, firma_clave_cifrada="gAAAA-token"))
    assert out.firma_clave_guardada is True
    assert "gAAAA-token" not in repr(out.__dict__)
```

- [ ] **Step 2: Run to verify they fail**

Run: `pytest tests/unit/application/test_empresas_clave_firma_repo.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement.**
  - PG: `firma_clave_cifrada` **no** va en el `INSERT`/`ON CONFLICT DO UPDATE` del upsert; sí en los `RETURNING`/`SELECT` de `upsert`, `obtener` y `listar`, y en `_to_entity`. `guardar_clave_firma` = `UPDATE empresas SET firma_clave_cifrada = %s WHERE id = %s` (rowcount 0 → `EntityNotFoundError`).
  - In-memory: `upsert` sobre una empresa existente conserva el `firma_clave_cifrada` guardado; `guardar_clave_firma` reemplaza la entidad con `dataclasses.replace`.
  - Esquema: agregar `firma_clave_cifrada text` después de `firma_vence` en `db/esquema_emision.sql`. Migración: `ALTER TABLE public.empresas ADD COLUMN IF NOT EXISTS firma_clave_cifrada text;`.
  - Cualquier otra subclase de `EmpresasRepository` en `tests/` debe implementar el método nuevo (buscar con `grep -rn "EmpresasRepository)" tests src`).

- [ ] **Step 4: Run tests**

Run: `pytest tests/unit -q` (y `TEST_DB_NAME=<base_test> pytest tests/integration -q` si hay Postgres disponible)
Expected: PASS, incluido `test_on_conflict_coincide_con_esquema.py`.

- [ ] **Step 5: Commit**

```bash
git add src/domain/empresas/entities/empresa.py src/application/empresas src/infrastructure/persistence db tests
git commit -m "feat: columna firma_clave_cifrada en empresas"
```

---

### Task 3: Subir firma con `guardar_clave` y eliminar la clave guardada

**Files:**
- Modify: `src/application/empresas/use_cases/subir_firma.py`
- Create: `src/application/empresas/use_cases/eliminar_clave_firma.py`
- Modify: `src/infrastructure/http/routes/empresas_routes.py`
- Modify: `src/composition/container.py` (cifrador y caso de uso nuevo)
- Modify: `README.md` (sección de firma: `guardar_clave`, `DELETE .../firma/clave`, `FIRMA_CLAVE_KEY`)
- Test: `tests/unit/application/test_empresas_subir_firma.py` (ampliar), `tests/e2e/test_empresas_clave_firma_e2e.py`

**Interfaces:**
- Consumes: `CifradorClaves`, `CifradorDeshabilitado`, `FernetCifradorClaves`, `AppConfig.firma_clave_keys` (Task 1); `EmpresasRepository.guardar_clave_firma`, `Empresa.firma_clave_cifrada` (Task 2).
- Produces:
  - `SubirFirmaEmpresaUseCase` gana el campo `cifrador: CifradorClaves = field(default_factory=CifradorDeshabilitado)` y `execute(self, ruc: str, contenido_b64: object, clave: object, guardar_clave: object = False) -> Result[Empresa]`.
  - `EliminarClaveFirmaUseCase(repository: EmpresasRepository, logger: ActivityLogger).execute(ruc: str) -> Result[Empresa]`.
  - `Container.cifrador_claves: CifradorClaves` y `Container.eliminar_clave_firma_use_case`. `cifrador_claves` = `FernetCifradorClaves(config.firma_clave_keys)` si hay llaves; si no, `CifradorDeshabilitado()`.

- [ ] **Step 1: Write the failing tests** (unit, sobre el fixture `mundo` existente, con `mundo.caso.cifrador = FernetCifradorClaves([LLAVE])`)

```python
def test_guardar_clave_la_cifra_en_la_empresa(mundo):
    r = mundo.caso.execute(RUC, _b64(hacer_p12()), CLAVE, guardar_clave=True)
    e = mundo.repo.obtener(ruc=RUC)
    assert r.is_success and e.firma_clave_cifrada and CLAVE not in e.firma_clave_cifrada
    assert mundo.caso.cifrador.descifrar(e.firma_clave_cifrada) == CLAVE
    assert mundo.logger.eventos[-1]["contexto"]["clave_guardada"] is True
    assert CLAVE not in repr(mundo.logger.eventos)

def test_subir_sin_guardar_clave_borra_la_anterior(mundo):
    mundo.caso.execute(RUC, _b64(hacer_p12()), CLAVE, guardar_clave=True)
    r = mundo.caso.execute(RUC, _b64(hacer_p12()), CLAVE)
    assert r.is_success and mundo.repo.obtener(ruc=RUC).firma_clave_cifrada is None

def test_guardar_clave_sin_llave_configurada_400_sin_tocar_nada(mundo):
    mundo.caso.cifrador = CifradorDeshabilitado()
    r = mundo.caso.execute(RUC, _b64(hacer_p12()), CLAVE, guardar_clave=True)
    assert r.is_failure and r.error.message == "No está configurada FIRMA_CLAVE_KEY: no se puede guardar la clave de la firma"
    _intacta(mundo)

@pytest.mark.parametrize("valor", ["true", 1, None, "si"])
def test_guardar_clave_no_booleano_400(mundo, valor):
    r = mundo.caso.execute(RUC, _b64(hacer_p12()), CLAVE, guardar_clave=valor)
    assert r.is_failure and r.error.message == "guardar_clave debe ser true o false."
    _intacta(mundo)

def test_clave_incorrecta_con_guardar_clave_no_guarda_nada(mundo):
    r = mundo.caso.execute(RUC, _b64(hacer_p12()), "otra", guardar_clave=True)
    assert r.is_failure
    _intacta(mundo)
```

`guardar_clave=None` desde HTTP: la ruta convierte "ausente" en `False` (`cuerpo.get("guardar_clave", False)`), así que un `null` explícito se rechaza.

E2E (`create_app().test_client()` con `_container_override` como en `test_empresas_firma_vence_e2e.py`):
- `PUT /api/empresas/<ruc>/firma` con `guardar_clave: true` → 200, `data.firma_clave_guardada is True`, y el texto de la respuesta no contiene la clave.
- `DELETE /api/empresas/<ruc>/firma/clave` → 200, `data.firma_clave_guardada is False`; con RUC inexistente → 404.
- `GET /api/empresas/<ruc>` → incluye `firma_clave_guardada` y no incluye `firma_clave_cifrada`.

- [ ] **Step 2: Run to verify they fail**

Run: `pytest tests/unit/application/test_empresas_subir_firma.py tests/e2e/test_empresas_clave_firma_e2e.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement.** Orden en `SubirFirmaEmpresaUseCase.execute`: validar que `guardar_clave` sea `bool` → si `True` y `not cifrador.habilitado` lanzar el error de llave → validar `.p12` y clave (como hoy) → cifrar (si aplica) → guardar archivo y upsert (como hoy) → `repository.guardar_clave_firma(id, cifrada_o_None)` → devolver la empresa con `firma_clave_cifrada` actualizado. Así nada se escribe si algo no valida. `EliminarClaveFirmaUseCase`: `EntityNotFoundError` si no existe; registra `empresa.firma_clave_eliminada` (`modulo="empresas"`, `id_empresa`). La ruta DELETE responde con `_archivo_respuesta`. Actualizar el docstring de `PUT /<ruc>/firma`.

- [ ] **Step 4: Run tests**

Run: `pytest tests/unit tests/e2e -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/application/empresas src/infrastructure/http/routes/empresas_routes.py src/composition/container.py README.md tests
git commit -m "feat: opcion guardar_clave al subir la firma y DELETE de la clave guardada"
```

---

### Task 4: Emitir sin `clave_firma` usando la clave guardada

**Files:**
- Modify: `src/application/emision/dtos/factura/create_xml_factura_dto.py`
- Modify: `src/application/emision/use_cases/documento/create_xml_documentos.py`
- Modify: `src/application/emision/use_cases/documento/avanzar_documento.py`
- Modify: `src/application/emision/use_cases/documento/emitir_documentos.py`
- Modify: `src/composition/emision_factory.py` (`EmisionDeps.cifrador`), `src/composition/container.py`
- Modify: `src/infrastructure/http/routes/emitidos_routes.py` (`/crear-xml`, `/emitir`)
- Modify: `src/infrastructure/tasks/emitir_documentos_task.py`
- Modify: `docs/emision-y-logs.md` (clave opcional cuando está guardada)
- Test: `tests/unit/application/test_emision_clave_guardada.py`; ajustar `tests/e2e/test_facturas_api_e2e.py:55`

**Interfaces:**
- Consumes: `CifradorClaves`, `ClaveNoDescifrableError`, `Container.cifrador_claves` (Task 1/3); `Empresa.firma_clave_cifrada` (Task 2).
- Produces:
  - `CreateXMLFacturasInput.clave_firma: str | None = None`. El DTO acepta `None` o un `str` no vacío; cualquier otro valor (incluido `""` o solo espacios) → `DomainValidationError("clave_firma debe ser texto no vacío.")`. Las rutas normalizan `""`/espacios a `None` antes de crear el DTO.
  - `CreateXMLDocumentosUseCase.cifrador: CifradorClaves = field(default_factory=CifradorDeshabilitado)` y método privado `_clave(self, empresa: Empresa, enviada: str | None) -> str`: enviada si viene; si no, `cifrador.descifrar(empresa.firma_clave_cifrada)`; si la empresa no tiene clave guardada → `DomainValidationError("Se necesita la contraseña de la firma.")`. Se resuelve **antes** del bucle de documentos (un solo error, ningún documento cambia).
  - `EmitirDocumentosUseCase.execute(scope, clave_firma: str | None, documentos)`; `AvanzarDocumentoUseCase.execute(..., clave_firma: str | None = None)` ya no exige la clave (delega en `create_xml`).
  - `EmisionDeps.cifrador: CifradorClaves = field(default_factory=CifradorDeshabilitado)`.

- [ ] **Step 1: Write the failing tests** (usando los helpers de `tests/helpers/emision_fixtures.py`, con una empresa cuyo `firma_clave_cifrada` = `FernetCifradorClaves([LLAVE]).cifrar("clave")` y un `xml_signer` espía que registra la clave recibida)

```python
def test_sin_clave_enviada_usa_la_guardada(em):
    r = em.services.create_xml.execute(CreateXMLFacturasInput(scope_de(em)))
    assert r.is_success and r.value.processed == 1 and em.signer.claves == ["clave"]

def test_clave_enviada_tiene_prioridad(em):
    em.services.create_xml.execute(CreateXMLFacturasInput(scope_de(em), "otra"))
    assert em.signer.claves == ["otra"]

def test_sin_enviada_ni_guardada_error_y_documento_pendiente(em_sin_clave):
    r = em_sin_clave.services.create_xml.execute(CreateXMLFacturasInput(scope_de(em_sin_clave)))
    assert r.is_failure and r.error.message == "Se necesita la contraseña de la firma."
    assert estado(em_sin_clave) == "PENDIENTE"

def test_llave_cambiada_error_claro(em):
    em.services.create_xml.cifrador = FernetCifradorClaves([OTRA_LLAVE])
    r = em.services.create_xml.execute(CreateXMLFacturasInput(scope_de(em)))
    assert r.is_failure and r.error.message == "La clave guardada de la firma no se puede descifrar; vuelva a subir la firma"
    eventos = repr(em.logger.eventos)
    assert em.clave_guardada_cifrada not in eventos and "'clave'" not in eventos
    assert estado(em) == "PENDIENTE"

def test_avanzar_pendiente_sin_clave_usa_la_guardada(em):
    assert em.services.avanzar.execute(scope_de(em), em.clave_acceso).is_success
```

El fixture `em` expone `clave_guardada_cifrada` (el token guardado en la empresa); la clave en claro de prueba es `"clave"`.

E2E (`tests/e2e/test_facturas_api_e2e.py`): `/emitir` sin `clave_firma` y empresa **sin** clave guardada → 400 con `"Se necesita la contraseña de la firma."`; con clave guardada → 202 y el payload encolado no tiene `clave_firma`.

- [ ] **Step 2: Run to verify they fail**

Run: `pytest tests/unit/application/test_emision_clave_guardada.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement.**
  - Rutas: `clave_firma = (data.get("clave_firma") or "").strip() or None`. En `/emitir`, si `clave_firma is None`, buscar la empresa con `container.empresas_repository.obtener(ruc=...)` y responder 400 `"Se necesita la contraseña de la firma."` si no tiene `firma_clave_cifrada`; el payload Celery incluye `"clave_firma"` solo si vino en la petición.
  - Tarea: `clave_firma=payload.get("clave_firma")`.
  - Container: `EmisionDeps(..., cifrador=cifrador_claves)`; `build_documento_services` lo pasa a `CreateXMLDocumentosUseCase`. Construir `cifrador_claves` una sola vez y compartirlo con Task 3.

- [ ] **Step 4: Run all tests**

Run: `pytest -q`
Expected: PASS (las pruebas existentes que pasan `"clave"` siguen igual).

- [ ] **Step 5: Commit**

```bash
git add src tests docs/emision-y-logs.md
git commit -m "feat: emitir con la clave de la firma guardada cuando no se envia clave_firma"
```

---

### Task 5: Rotación de la llave

**Files:**
- Create: `src/composition/rotar_claves_firma.py` (ejecutable con `python -m src.composition.rotar_claves_firma`)
- Modify: `src/infrastructure/adapters/cifrado/fernet_cifrador.py` (`rotar`)
- Modify: `README.md` (procedimiento de rotación)
- Test: `tests/unit/application/test_rotar_claves_firma.py`

**Interfaces:**
- Consumes: `FernetCifradorClaves`, `EmpresasRepository.listar/guardar_clave_firma`, `Container`.
- Produces:
  - `FernetCifradorClaves.rotar(self, token: str) -> str` (`MultiFernet.rotate`).
  - `rotar_claves(repository: EmpresasRepository, cifrador: FernetCifradorClaves) -> tuple[int, int]` — (rotadas, fallidas); recorre todas las páginas de `listar`, solo empresas con `firma_clave_cifrada`; una que no descifra cuenta como fallida y no se toca. `main()` imprime ambos números (nunca RUC + token) y sale con código 1 si hubo fallidas.

- [ ] **Step 1: Write the failing test**

```python
def test_rota_a_la_llave_nueva():
    repo, emp = empresa_con_clave(FernetCifradorClaves([LLAVE_VIEJA]).cifrar("clave"))
    assert rotar_claves(repo, FernetCifradorClaves([LLAVE_NUEVA, LLAVE_VIEJA])) == (1, 0)
    assert FernetCifradorClaves([LLAVE_NUEVA]).descifrar(repo.obtener(id=emp.id).firma_clave_cifrada) == "clave"

def test_token_ilegible_cuenta_como_fallida_y_no_se_toca():
    repo, emp = empresa_con_clave("token-roto")
    assert rotar_claves(repo, FernetCifradorClaves([LLAVE_NUEVA])) == (0, 1)
    assert repo.obtener(id=emp.id).firma_clave_cifrada == "token-roto"
```

- [ ] **Step 2: Run to verify it fails** — `pytest tests/unit/application/test_rotar_claves_firma.py -v` → FAIL.
- [ ] **Step 3: Implement** as in Interfaces; README: generar llave nueva → `FIRMA_CLAVE_KEY=<nueva>,<vieja>` → reiniciar → `python -m src.composition.rotar_claves_firma` → quitar la vieja.
- [ ] **Step 4: Run** — `pytest -q` → PASS.
- [ ] **Step 5: Commit**

```bash
git add src/composition/rotar_claves_firma.py src/infrastructure/adapters/cifrado README.md tests/unit/application/test_rotar_claves_firma.py
git commit -m "feat: comando para rotar la llave de las claves de firma guardadas"
```
