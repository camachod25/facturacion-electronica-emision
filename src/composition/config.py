from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


def _load_dotenv(dotenv_path: str | Path = ".env") -> None:
    """Carga variables de un archivo .env a os.environ sin pisar existentes."""
    path = Path(dotenv_path)
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _ruc_proveedor_env() -> str:
    ruc = os.getenv("SRI_RUC_PROVEEDOR_FACTURACION", "").strip()
    if ruc and not (len(ruc) == 13 and ruc.isascii() and ruc.isdigit()):
        raise ValueError("SRI_RUC_PROVEEDOR_FACTURACION debe ser un RUC de 13 digitos.")
    return ruc


def _opcional_env(nombre: str) -> str | None:
    """Valor de la variable sin espacios; vacia o ausente = None."""
    return (os.getenv(nombre) or "").strip() or None


def _firma_clave_keys_env() -> tuple[str, ...]:
    return tuple(k.strip() for k in os.getenv("FIRMA_CLAVE_KEY", "").split(",") if k.strip())


@dataclass(frozen=True)
class AppConfig:
    persistence: str
    flask_env: str
    flask_port: int
    db_user: str | None
    db_password: str | None
    db_host: str | None
    db_port: int | None
    db_name: str | None
    file_storage: str | None
    fs_credentials: str | None
    fs_bucket: str | None
    fs_path: str
    celery_broker: str | None
    celery_backend: str | None
    mail_server: str | None
    mail_username: str | None
    mail_password: str | None
    mail_port: int | None
    sri_test_url: str | None
    sri_prod_url: str | None
    log_db_level: str
    log_retention_days: int
    log_retention_days_errors: int
    log_purge_cron_hour: int
    # RUC del proveedor del sistema de facturacion (Res. SRI NAC-DGERCGC26-00000027): va en infoAdicional de cada XML.
    sri_ruc_proveedor: str = ""
    # Repaso periodico de RIDE: cada cuantas horas y cuantos dias hacia atras revisa (genera solo los que falten)
    rides_repaso_cada_horas: int = 3
    rides_repaso_dias: int = 3
    # Llaves Fernet para cifrar la clave de la firma guardada (FIRMA_CLAVE_KEY, separadas por coma; la primera cifra).
    firma_clave_keys: tuple[str, ...] = ()
    # Storage en Alfresco (FILE_STORAGE=alfresco): API REST v1 bajo la carpeta ALFRESCO_ROOT_NODE.
    alfresco_url: str | None = None
    alfresco_user: str | None = None
    alfresco_password: str | None = None
    alfresco_root_node: str | None = None
    alfresco_timeout: float = 60.0

    @classmethod
    def from_env(cls) -> "AppConfig":
        db_port_raw = os.getenv("DB_PORT")
        return cls(
            persistence=os.getenv("PERSISTENCE", "in_memory").strip().lower(),
            flask_env=os.getenv("FLASK_ENV", "development"),
            flask_port=int(os.getenv("FLASK_PORT", "5000")),
            db_user=os.getenv("DB_USER"),
            db_password=os.getenv("DB_PASSWORD"),
            db_host=os.getenv("DB_HOST"),
            db_port=int(db_port_raw) if db_port_raw else None,
            db_name=os.getenv("DB_NAME"),
            file_storage=os.getenv("FILE_STORAGE", "local").strip().lower(),
            fs_credentials=os.getenv("FILE_STORAGE_CREDENTIALS"),
            fs_bucket=os.getenv("FILE_STORAGE_BUCKET"),
            fs_path=os.getenv("FILE_STORAGE_PATH", "storage"),
            celery_broker=os.getenv("CELERY_BROKER_URL"),
            celery_backend=os.getenv("CELERY_RESULT_BACKEND"),
            mail_server=os.getenv("MAIL_SERVER"),
            mail_username=os.getenv("MAIL_USERNAME"),
            mail_password=os.getenv("MAIL_PASSWORD"),
            mail_port=os.getenv("MAIL_PORT"),
            sri_test_url=os.getenv("SRI_TEST"),
            sri_prod_url=os.getenv("SRI_PROD"),
            log_db_level=os.getenv("LOG_DB_LEVEL", "info").strip().lower(),
            log_retention_days=int(os.getenv("LOG_RETENTION_DAYS", "30")),
            log_retention_days_errors=int(os.getenv("LOG_RETENTION_DAYS_ERRORS", "180")),
            log_purge_cron_hour=int(os.getenv("LOG_PURGE_HOUR", "3")),
            sri_ruc_proveedor=_ruc_proveedor_env(),
            rides_repaso_cada_horas=int(os.getenv("RIDES_REPASO_CADA_HORAS", "3")),
            rides_repaso_dias=int(os.getenv("RIDES_REPASO_DIAS", "3")),
            firma_clave_keys=_firma_clave_keys_env(),
            alfresco_url=_opcional_env("ALFRESCO_URL"),
            alfresco_user=_opcional_env("ALFRESCO_USER"),
            alfresco_password=_opcional_env("ALFRESCO_PASSWORD"),
            alfresco_root_node=_opcional_env("ALFRESCO_ROOT_NODE"),
            alfresco_timeout=float(_opcional_env("ALFRESCO_TIMEOUT") or "60"),
        )


@lru_cache(maxsize=1)
def get_config() -> AppConfig:
    _load_dotenv(".env")
    return AppConfig.from_env()
