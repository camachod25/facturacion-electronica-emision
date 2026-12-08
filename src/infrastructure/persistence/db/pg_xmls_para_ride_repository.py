from __future__ import annotations

from datetime import datetime

from src.application.rides.ports.xmls_para_ride_repository import XmlParaRide, XmlsParaRideRepository
from src.domain.errors.domain_errors import DomainValidationError
from src.infrastructure.persistence.db.pg_repository import PgConnectionConfig, psycopg2

_TABLA_EMITIDOS = {
    "facturas": "cab_facturas",
    "notas_credito": "cab_notas_credito",
    "notas_debito": "cab_notas_debito",
    "liquidaciones": "cab_liquidaciones",
    "retenciones": "cab_retenciones",
    "guias_remision": "cab_guias_remision",
}

_SQL_EMITIDOS = """
    SELECT d.id, d.xml_autorizado, d.clave_acceso, e.logo, d.fecha_autorizacion
    FROM {tabla} d
    LEFT JOIN empresas e ON e.id = d.empresa
    WHERE d.estado_sri = 'AUTORIZADO'
      AND d.xml_autorizado IS NOT NULL AND d.xml_autorizado <> ''
      AND d.id > %s{filtro_fecha}
    ORDER BY d.id
    LIMIT %s
"""

class PgXmlsParaRideRepository(XmlsParaRideRepository):
    def __init__(self, config: PgConnectionConfig) -> None:
        if psycopg2 is None:
            raise RuntimeError(
                "psycopg2 no está instalado. Instala psycopg2-binary para usar PgXmlsParaRideRepository."
            )
        self._config = config

    def _connect(self):
        return psycopg2.connect(
            host=self._config.host, port=self._config.port, dbname=self._config.dbname,
            user=self._config.user, password=self._config.password,
        )

    def listar(
        self, origen: str, despues_de_id: int, limite: int, desde: datetime | None = None
    ) -> list[XmlParaRide]:
        if origen in _TABLA_EMITIDOS:
            sql, columna_fecha = _SQL_EMITIDOS.replace("{tabla}", _TABLA_EMITIDOS[origen]), "d.fecha_autorizacion"
        else:
            raise DomainValidationError(f"Origen '{origen}' no valido.")
        params: list = [despues_de_id]
        filtro = ""
        if desde is not None:
            filtro = f" AND {columna_fecha} >= %s"
            params.append(desde)
        params.append(limite)
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql.replace("{filtro_fecha}", filtro), params)
                return [
                    XmlParaRide(id=int(f[0]), ruta_xml=f[1], clave_acceso=f[2], logo=f[3], fecha=f[4])
                    for f in cursor.fetchall()
                ]
