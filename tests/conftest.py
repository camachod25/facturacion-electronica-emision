from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
root_str = str(ROOT_DIR)

if root_str not in sys.path:
    sys.path.insert(0, root_str)

# Los tests e2e existentes no envian API key; la autenticacion se prueba explicitamente en test_api_key_auth_e2e.
os.environ["API_AUTH_ENABLED"] = "false"
# Los tests que usan el container real no deben escribir logs en la BD configurada en .env.
os.environ["LOG_DB_LEVEL"] = "critical"
