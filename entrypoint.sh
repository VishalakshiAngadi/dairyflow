#!/usr/bin/env sh
set -e

echo "[DairyFlow] Starting container entrypoint..."

# Initialize or verify database tables
echo "[DairyFlow] Running database initialization..."
python -m app.init_db "${FLASK_ENV:-production}"

# Execute passed command (defaults to gunicorn via Dockerfile CMD)
echo "[DairyFlow] Executing application command: $@"
exec "$@"
