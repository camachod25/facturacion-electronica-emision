-- Clave de la firma electronica cifrada con FIRMA_CLAVE_KEY (Fernet). NULL = no hay clave guardada.
-- Para bases creadas antes de este cambio: psql -d emision -f db/migraciones/2026-12-18-firma-clave-cifrada.sql
ALTER TABLE public.empresas ADD COLUMN IF NOT EXISTS firma_clave_cifrada text;
