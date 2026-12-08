from __future__ import annotations

from datetime import datetime

from src.application.logs.ports.logs_repository import LogFiltros, LogsRepository
from src.domain.logs.entities.log_entry import NIVELES, ORDEN_NIVEL, LogEntry
from src.infrastructure.persistence.db.pg_repository import Json, PgConnectionConfig, psycopg2

_COLUMNAS = (
    "id, tipo, fecha, mensaje, modulo, funcion, traceback, evento, clave_acceso, "
    "id_empresa, referencia, contexto"
)


def _escape_like(valor: str) -> str:
    return valor.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class PgLogsRepository(LogsRepository):
    def __init__(self, config: PgConnectionConfig) -> None:
        if psycopg2 is None:
            raise RuntimeError("psycopg2 no está instalado. Instala psycopg2-binary para usar PgLogsRepository.")
        self._config = config

    def _connect(self):
        return psycopg2.connect(
            host=self._config.host, port=self._config.port, dbname=self._config.dbname,
            user=self._config.user, password=self._config.password,
        )

    def guardar(self, entry: LogEntry) -> LogEntry:
        sql = f"""
            INSERT INTO logs (tipo, fecha, mensaje, modulo, funcion, traceback, evento, clave_acceso,
                              id_empresa, referencia, contexto)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id
        """
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    sql,
                    (entry.tipo, entry.fecha, entry.mensaje, entry.modulo, entry.funcion, entry.traceback,
                     entry.evento, entry.clave_acceso, entry.id_empresa, entry.referencia,
                     Json(entry.contexto, dumps=_dumps)),
                )
                nuevo_id = cur.fetchone()[0]
            conn.commit()
        return LogEntry(**{**entry.__dict__, "id": nuevo_id})

    @staticmethod
    def _where(f: LogFiltros) -> tuple[str, list]:
        clausulas: list[str] = []
        params: list = []
        simples = {
            "id": f.id, "tipo": f.tipo, "modulo": f.modulo, "clave_acceso": f.clave_acceso,
            "id_empresa": f.id_empresa, "referencia": f.referencia,
        }
        for columna, valor in simples.items():
            if valor is not None:
                clausulas.append(f"{columna} = %s")
                params.append(valor)
        if f.nivel_minimo:
            clausulas.append("tipo = ANY(%s)")
            params.append([n for n in NIVELES if ORDEN_NIVEL[n] >= ORDEN_NIVEL[f.nivel_minimo]])
        if f.desde:
            clausulas.append("fecha >= %s")
            params.append(f.desde)
        if f.hasta:
            clausulas.append("fecha < %s")
            params.append(f.hasta)
        if f.evento:
            clausulas.append("evento LIKE %s ESCAPE '\\'")
            params.append(_escape_like(f.evento) + "%")
        if f.texto:
            clausulas.append("mensaje ILIKE %s ESCAPE '\\'")
            params.append("%" + _escape_like(f.texto) + "%")
        return (f"WHERE {' AND '.join(clausulas)}" if clausulas else ""), params

    def listar(self, filtros: LogFiltros, page: int = 1, limit: int = 50, ascendente: bool = False) -> list[LogEntry]:
        where, params = self._where(filtros)
        orden = "ASC" if ascendente else "DESC"
        limit = max(1, int(limit))
        offset = (max(1, int(page)) - 1) * limit
        sql = f"SELECT {_COLUMNAS} FROM logs {where} ORDER BY fecha {orden}, id {orden} LIMIT %s OFFSET %s"
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, [*params, limit, offset])
                columnas = [d[0] for d in cur.description]
                return [self._to_entity(dict(zip(columnas, r))) for r in cur.fetchall()]

    def contar(self, filtros: LogFiltros) -> int:
        where, params = self._where(filtros)
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(f"SELECT COUNT(*) FROM logs {where}", params)
                return int(cur.fetchone()[0])

    def purgar(self, antes_de: datetime, nivel_maximo: str | None = None) -> int:
        sql, params = "DELETE FROM logs WHERE fecha < %s", [antes_de]
        if nivel_maximo:
            sql += " AND tipo = ANY(%s)"
            params.append([n for n in NIVELES if ORDEN_NIVEL[n] <= ORDEN_NIVEL[nivel_maximo]])
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                borrados = cur.rowcount
            conn.commit()
        return borrados

    @staticmethod
    def _to_entity(r: dict) -> LogEntry:
        tipo = r["tipo"] if r["tipo"] in NIVELES else "info"  # el sistema anterior guardaba otros textos
        return LogEntry(
            id=r["id"], tipo=tipo, fecha=r["fecha"], mensaje=r["mensaje"] or "-", modulo=r["modulo"] or "-",
            funcion=r["funcion"], traceback=r["traceback"], evento=r["evento"], clave_acceso=r["clave_acceso"],
            id_empresa=r["id_empresa"], referencia=r["referencia"],
            contexto=r["contexto"] or {},
        )


def _dumps(valor) -> str:
    import json

    return json.dumps(valor, default=str, ensure_ascii=False)
