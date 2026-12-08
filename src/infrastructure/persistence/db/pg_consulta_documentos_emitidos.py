from __future__ import annotations

from src.application.emision.ports.consulta_documentos_emitidos import ConsultaDocumentosEmitidos
from src.infrastructure.persistence.db.pg_repository import PgConnectionConfig, psycopg2

_TABLAS = (
    "cab_facturas",
    "cab_notas_credito",
    "cab_notas_debito",
    "cab_retenciones",
    "cab_liquidaciones",
    "cab_guias_remision",
)


class PgConsultaDocumentosEmitidos(ConsultaDocumentosEmitidos):
    def __init__(self, config: PgConnectionConfig) -> None:
        if psycopg2 is None:
            raise RuntimeError(
                "psycopg2 no está instalado. Instala psycopg2-binary para usar PgConsultaDocumentosEmitidos."
            )
        self._config = config

    def _connect(self):
        return psycopg2.connect(
            host=self._config.host, port=self._config.port, dbname=self._config.dbname,
            user=self._config.user, password=self._config.password,
        )

    def hay_documentos(
        self, id_empresa: int, estab: str, pto_emi: str | None = None, ambiente: int | None = None
    ) -> bool:
        condiciones = ["empresa = %s", "estab = %s"]
        params: list[object] = [id_empresa, estab]
        if pto_emi is not None:
            condiciones.append("pto_emi = %s")
            params.append(pto_emi)
        if ambiente is not None:
            condiciones.append("ambiente = %s")
            params.append(ambiente)
        donde = " AND ".join(condiciones)
        sql = " UNION ALL ".join(f"SELECT EXISTS (SELECT 1 FROM {tabla} WHERE {donde})" for tabla in _TABLAS)
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, tuple(params) * len(_TABLAS))
                return any(fila[0] for fila in cursor.fetchall())
