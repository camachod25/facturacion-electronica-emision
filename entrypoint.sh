#!/bin/sh

# Esperar a que PostgreSQL esté disponible
echo "Esperando a PostgreSQL en ${DB_HOST}:${DB_PORT}…"
until nc -z "${DB_HOST}" "${DB_PORT}"; do
    sleep 1
done
echo "PostgreSQL listo"

# Lanzar la aplicación con Gunicorn (src/main.py expone `app`)
exec gunicorn --bind 0.0.0.0:5000 --workers="${GUNICORN_WORKERS:-4}" --timeout "${GUNICORN_TIMEOUT:-120}" src.main:app
