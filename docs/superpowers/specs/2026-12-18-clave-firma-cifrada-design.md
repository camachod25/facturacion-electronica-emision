# Clave de la firma electrónica cifrada en la base — diseño

## Intención

Hoy el `.p12` de la empresa queda en el storage (`/firmas/<ruc>/<ruc>.p12`) y su clave nunca se guarda: cada emisión
debe enviarla en `clave_firma`. Se agrega la **opción** de guardar la clave cifrada en la tabla `empresas`, al subir la
firma, para que el sistema pueda firmar sin que el cliente la envíe. El `.p12` sigue en el storage, sin cambios.

## Objetivos

- `PUT /api/empresas/<ruc>/firma` acepta `"guardar_clave": true` (opcional, por defecto `false`). Si es `true`, la clave
  validada se cifra con Fernet y se guarda en `empresas.firma_clave_cifrada`.
- Al emitir (`/crear-xml`, `/emitir`, avanzar un documento), `clave_firma` pasa a ser opcional: si no viene, se usa la
  clave guardada; si viene, tiene prioridad sobre la guardada.
- Las respuestas de empresa exponen `firma_clave_guardada: bool`; nunca la clave ni el texto cifrado.

## No objetivos

- Mover el `.p12` a la base o cifrarlo.
- Que el reproceso automático (Celery beat) firme los `PENDIENTE` con la clave guardada (posible paso siguiente).
- KMS externo.

## Anti-objetivos

- Que la clave (en claro o cifrada) aparezca en logs, respuestas, mensajes de error o en el payload de la tarea Celery
  cuando no la mandó el cliente.
- Que una clave vieja quede guardada junto a un `.p12` nuevo que no abre.

## Enfoques considerados

- **Fernet con llave en `.env` (elegido por el usuario).** `cryptography` ya está instalada; rotación con `MultiFernet`.
- AES-GCM con el RUC como dato asociado: ata el cifrado a la empresa, más código propio por poca ganancia.
- `pgcrypto`: la llave viajaría en el SQL y quedaría en logs de Postgres; rompe el repositorio en memoria. Descartado.
- KMS (GCP): dependencia de nube y latencia en cada firma. Descartado por ahora.

## Diseño

- **Config:** `FIRMA_CLAVE_KEY` en `.env` — una o varias llaves Fernet separadas por coma; la primera cifra, todas
  descifran (`MultiFernet`). Documentada en `.env.example` con el comando para generarla.
- **Puerto** `CifradorClaves` (application) con `cifrar(str) -> str` y `descifrar(str) -> str`; adaptador
  `FernetCifradorClaves` (infrastructure). Si `FIRMA_CLAVE_KEY` no está definida, se inyecta un cifrador deshabilitado:
  pedir `guardar_clave: true` responde 400 con un mensaje claro, y todo lo demás funciona como hoy.
- **Esquema:** columna `empresas.firma_clave_cifrada text NULL`, en `db/esquema_emision.sql` y un script de migración
  `db/migraciones/2026-12-18-firma-clave-cifrada.sql` (`ALTER TABLE ... ADD COLUMN IF NOT EXISTS`).
- **Entidad `Empresa`:** campo `firma_clave_cifrada: str | None = None` (es un valor opaco; el dominio no descifra).
  El upsert general de empresas no lo acepta ni lo sobrescribe (como `firma_vence`).
- **Subir firma:** si `guardar_clave` es `true`, guarda la clave cifrada; si es `false`, **borra** la que hubiera
  (la clave anterior puede no abrir el `.p12` nuevo).
- **Borrar la clave:** `DELETE /api/empresas/<ruc>/firma/clave` deja la columna en `NULL`.
- **Emisión:** `CreateXMLDocumentosUseCase` resuelve la clave: la del DTO si viene; si no, descifra la guardada; si no
  hay ninguna, el error actual ("Se necesita la contraseña de la firma"). Si la guardada no descifra (llave cambiada),
  error claro sin detalles. Las rutas y la tarea `emitir` ya no exigen `clave_firma`; la tarea Celery no transporta la
  clave guardada, la descifra el worker.
- **Rotación:** comando `python -m src.composition.rotar_claves_firma` que vuelve a cifrar todas las claves guardadas
  con la primera llave de `FIRMA_CLAVE_KEY`, para luego retirar la vieja.
- **Logs:** `empresa.firma_actualizada` agrega `clave_guardada: true/false` en el contexto; nuevo evento
  `empresa.firma_clave_eliminada`.

## Queda al criterio del implementador

- Nombres exactos de módulos y tests; ubicación del cifrador deshabilitado.
- Pruebas: unitarias del cifrador y de los casos de uso, e2e del flujo subir con `guardar_clave` → emitir sin
  `clave_firma`, e integración PG de la columna nueva.
