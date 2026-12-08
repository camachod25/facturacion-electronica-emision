from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from src.application.emision.ports.documento_repository import (
    DocumentoEmitidoRepository,
    DocumentoFiltros,
    DocumentoReporteRow,
    DocumentoTotales,
)
from src.domain.errors.domain_errors import EntityNotFoundError
from src.infrastructure.persistence.db.pg_repository import PgConnectionConfig, psycopg2

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TablasDocumento:
    """Nombres de tablas/columnas de un tipo de comprobante (para las consultas comunes)."""

    cab: str
    columnas_cabecera: str                 # SELECT de la cabecera
    # Tablas hijas directas de la cabecera: (tabla, columna_fk). Se borran/leen al cambiar la cabecera.
    hijos: tuple[tuple[str, str], ...] = ()
    # Detalle con impuestos (factura, nota de credito, liquidacion): para el reporte de montos.
    det: str | None = None
    det_fk: str | None = None
    det_precio: str | None = None
    det_impuestos: str | None = None
    det_adicionales: str | None = None
    # Columnas de la cabecera que NO se pisan al recibir de nuevo el documento.
    conservar: tuple[str, ...] = ("mensaje_sri", "fecha_autorizacion", "xml_enviado", "xml_autorizado")
    # Columnas de receptor para el filtro 'emitido_a' y el reporte.
    receptor_nombre: str = "razon_social_comprador"
    receptor_id: str = "id_comprador"
    receptor_id_alias: str = "id_comprador"   # nombre de la columna en el reporte (id_proveedor, ...)
    campo_fecha: str = "fecha_emision"


_SUB_BASE = (
    "SELECT COALESCE(SUM(i.base_imponible), 0) FROM {det} d JOIN {imp} i ON i.id_detalle = d.id "
    "WHERE d.{fk} = c.id AND i.codigo = 2 AND i.codigo_porcentaje = {pct}"
)


class PgDocumentoRepositoryBase(DocumentoEmitidoRepository):
    """Logica Postgres comun. Cada tipo aporta sus tablas, el mapeo de la cabecera/hijos y la entidad."""

    tablas: TablasDocumento

    def __init__(self, config: PgConnectionConfig) -> None:
        if psycopg2 is None:
            raise RuntimeError("psycopg2 no está instalado. Instala psycopg2-binary para usar este repositorio.")
        self._config = config

    def _connect(self):
        return psycopg2.connect(
            host=self._config.host, port=self._config.port, dbname=self._config.dbname,
            user=self._config.user, password=self._config.password,
        )

    # ------------------------------------------------------------ puntos de extension
    def _valores_cabecera(self, doc: Any) -> dict[str, Any]:
        raise NotImplementedError

    def _insertar_hijos(self, cur, id_doc: int, doc: Any) -> None:
        raise NotImplementedError

    def _borrar_hijos(self, cur, id_doc: int) -> None:
        for tabla, fk in self.tablas.hijos:
            cur.execute(f"DELETE FROM {tabla} WHERE {fk} = %s", (id_doc,))

    def _cargar_hijos(self, cur, ids: list[int]) -> Any:
        raise NotImplementedError

    def _to_entity(self, cabecera: dict, hijos: Any) -> Any:
        raise NotImplementedError

    # ------------------------------------------------------------ escritura
    def upsert(self, doc: Any) -> tuple[Any, bool]:
        t = self.tablas
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(f"SELECT id FROM {t.cab} WHERE clave_acceso = %s", (doc.clave_acceso.valor,))
                row = cur.fetchone()
                if row is None:
                    id_doc = self._insertar_cabecera(cur, doc)
                    creado = True
                else:
                    id_doc = row[0]
                    self._actualizar_cabecera(cur, id_doc, doc)
                    self._borrar_hijos(cur, id_doc)
                    creado = False
                self._insertar_hijos(cur, id_doc, doc)
            conn.commit()
        doc.id = id_doc
        return self.obtener(id=id_doc) or doc, creado

    def _insertar_cabecera(self, cur, doc: Any) -> int:
        valores = self._valores_cabecera(doc)
        columnas = ", ".join(valores)
        marcas = ", ".join(f"%({c})s" for c in valores)
        cur.execute(f"INSERT INTO {self.tablas.cab} ({columnas}) VALUES ({marcas}) RETURNING id", valores)
        return cur.fetchone()[0]

    def _actualizar_cabecera(self, cur, id_doc: int, doc: Any) -> None:
        valores = self._valores_cabecera(doc)
        for conservar in self.tablas.conservar:
            valores.pop(conservar, None)
        asignaciones = ", ".join(f"{c} = %({c})s" for c in valores)
        cur.execute(
            f"UPDATE {self.tablas.cab} SET {asignaciones} WHERE id = %(id)s", {**valores, "id": id_doc}
        )

    def actualizar_estado(self, doc: Any) -> None:
        sql = f"""
            UPDATE {self.tablas.cab} SET
                estado_sri = %s, mensaje_sri = %s, fecha_autorizacion = %s, estado_consolidacion = %s,
                xml_enviado = %s, xml_autorizado = %s
            WHERE id = %s
        """
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    sql,
                    (doc.estado_sri.valor, doc.mensaje_sri, doc.fecha_autorizacion, doc.estado_consolidacion,
                     doc.xml_enviado, doc.xml_autorizado, doc.id),
                )
                if cur.rowcount == 0:
                    raise EntityNotFoundError("Documento", doc.id)
            conn.commit()

    def marcar_correo_enviado(self, doc: Any) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(f"UPDATE {self.tablas.cab} SET correo_enviado = now() WHERE id = %s", (doc.id,))
            conn.commit()

    def eliminar(self, id: int | None = None, clave_acceso: str | None = None) -> None:
        campo, valor = ("id", id) if id is not None else ("clave_acceso", clave_acceso)
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(f"SELECT id FROM {self.tablas.cab} WHERE {campo} = %s", (valor,))
                row = cur.fetchone()
                if row is None:
                    raise EntityNotFoundError("Documento", valor)
                self._borrar_hijos(cur, row[0])
                cur.execute(f"DELETE FROM {self.tablas.cab} WHERE id = %s", (row[0],))
            conn.commit()

    # ------------------------------------------------------------ lectura
    def obtener(self, id: int | None = None, clave_acceso: str | None = None, empresas: tuple[int, ...] = ()) -> Any | None:
        if id is None and clave_acceso is None:
            return None
        clausulas, params = [], []
        if id is not None:
            clausulas.append("id = %s")
            params.append(id)
        if clave_acceso is not None:
            clausulas.append("clave_acceso = %s")
            params.append(clave_acceso)
        if empresas:
            clausulas.append("empresa = ANY(%s)")
            params.append(list(empresas))
        docs = self._cargar(f"WHERE {' AND '.join(clausulas)} LIMIT 1", params)
        return docs[0] if docs else None

    def listar_por_estado(
        self,
        empresa: int,
        estados: tuple[str, ...] = (),
        estado_consolidacion: str | None = None,
        clave_acceso: str | None = None,
        correo_pendiente: bool = False,
    ) -> list[Any]:
        clausulas, params = ["empresa = %s"], [empresa]
        if estados:
            clausulas.append("estado_sri = ANY(%s)")
            params.append(list(estados))
        if estado_consolidacion is not None:
            clausulas.append("estado_consolidacion = %s")
            params.append(estado_consolidacion)
        if clave_acceso is not None:
            clausulas.append("clave_acceso = %s")
            params.append(clave_acceso)
        if correo_pendiente:
            clausulas.append("correo_enviado IS NULL")
        return self._cargar(f"WHERE {' AND '.join(clausulas)} ORDER BY id", params)

    def _cargar(self, where_sql: str, params: list) -> list[Any]:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(f"SELECT {self.tablas.columnas_cabecera} FROM {self.tablas.cab} {where_sql}", params)
                columnas = [d[0] for d in cur.description]
                cabeceras = [dict(zip(columnas, r)) for r in cur.fetchall()]
                if not cabeceras:
                    return []
                hijos = self._cargar_hijos(cur, [c["id"] for c in cabeceras])

        docs = []
        for cab in cabeceras:
            try:
                docs.append(self._to_entity(cab, hijos))
            except Exception:
                # Un registro historico invalido no debe frenar el resto del lote.
                logger.warning("Documento %s ignorado: datos invalidos", cab.get("clave_acceso"), exc_info=True)
        return docs

    @staticmethod
    def filas(cur, sql: str, ids: list[int]) -> list[dict]:
        cur.execute(sql, (ids,))
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    # ------------------------------------------------------------ reporte
    def _where(self, f: DocumentoFiltros) -> tuple[str, list]:
        t = self.tablas
        clausulas: list[str] = []
        params: list = []
        if f.empresas:
            clausulas.append("c.empresa = ANY(%s)")
            params.append(list(f.empresas))
        if f.emitido_a:
            clausulas.append(f"(c.{t.receptor_nombre} ILIKE %s OR c.{t.receptor_id} ILIKE %s)")
            params.extend([f"%{f.emitido_a}%"] * 2)
        if f.fecha_desde:
            clausulas.append(f"c.{t.campo_fecha} >= %s")
            params.append(f.fecha_desde)
        if f.fecha_hasta:
            clausulas.append(f"c.{t.campo_fecha} <= %s")
            params.append(f.fecha_hasta)
        for campo in ("estab", "pto_emi", "secuencial", "clave_acceso"):
            valor = getattr(f, campo)
            if valor:
                clausulas.append(f"c.{campo} = %s")
                params.append(valor)
        if f.estados:
            clausulas.append("c.estado_sri = ANY(%s)")
            params.append(list(f.estados))
        if f.ambiente:
            clausulas.append("c.ambiente = %s")
            params.append(f.ambiente)
        return (f"WHERE {' AND '.join(clausulas)}" if clausulas else ""), params

    # ---- columnas del reporte. Cada columna es (nombre, expresion SQL) con alias de tabla c=cabecera, e=empresa, a=ambiente.
    def _num_sql(self) -> str:
        return "concat(c.estab, '-', c.pto_emi, '-', c.secuencial)"

    def _columnas_reporte(self) -> list[tuple[str, str]]:
        """Reporte de comprobantes con detalles e impuestos (factura, nota de credito, liquidacion)."""
        t = self.tablas
        m = self._montos_detalle()
        return [
            ("ambiente", "a.nombre"), ("ruc", "e.ruc"), ("razon_social", "e.razon_social"),
            ("fecha_emision", f"to_char(c.{t.campo_fecha}, 'DD-MM-YYYY')"),
            ("clave_acceso", "c.clave_acceso"), ("estado_sri", "c.estado_sri"),
            ("numero", self._num_sql()), ("emitido_a", f"c.{t.receptor_nombre}"),
            (t.receptor_id_alias, f"c.{t.receptor_id}"), ("mensaje_sri", "c.mensaje_sri"),
            ("sub_0", f"({m['sub_0']})"), ("sub_15", f"({m['sub_15']})"), ("descuento", f"({m['descuento']})"),
            ("iva", f"({m['iva']})"),
            ("total", f"(({m['val_imps']}) - ({m['descuento']}) + {self._propina_sql()} + ({m['sin_imp']}))"),
            ("total_sin_impuestos", f"({m['sin_imp']})"),
            ("total_impuestos", f"({m['val_imps']})"),
            ("importe_total", f"(({m['sin_imp']}) + ({m['val_imps']}) + {self._propina_sql()})"),
        ]

    def _columnas_totales(self) -> list[tuple[str, str]]:
        m = self._montos_detalle()
        return [
            ("tot_sub_0", f"({m['sub_0']})"), ("tot_sub_15", f"({m['sub_15']})"),
            ("tot_descuento", f"({m['descuento']})"), ("tot_iva", f"({m['iva_15']})"),
            ("tot", f"(({m['base_mas_valor']}) - ({m['descuento']}))"),
        ]

    def _montos_detalle(self) -> dict[str, str]:
        """Subconsultas por documento (alias `c`) para sub_0, sub_15, descuento, iva y total."""
        t = self.tablas
        base = lambda pct: _SUB_BASE.format(det=t.det, imp=t.det_impuestos, fk=t.det_fk, pct=pct)
        join = f"FROM {t.det} d JOIN {t.det_impuestos} i ON i.id_detalle = d.id WHERE d.{t.det_fk} = c.id"
        return {
            "sub_0": base(0),
            "sub_15": base(4),
            "descuento": f"SELECT COALESCE(SUM(d.descuento), 0) FROM {t.det} d WHERE d.{t.det_fk} = c.id",
            "iva": f"SELECT COALESCE(SUM(i.valor), 0) {join} AND i.codigo = 2",
            "iva_15": f"SELECT COALESCE(SUM(i.valor), 0) {join} AND i.codigo = 2 AND i.codigo_porcentaje = 4",
            "val_imps": f"SELECT COALESCE(SUM(i.valor), 0) {join}",
            "sin_imp": f"SELECT COALESCE(SUM(d.{t.det_precio}), 0) FROM {t.det} d WHERE d.{t.det_fk} = c.id",
            "base_mas_valor": f"SELECT COALESCE(SUM(i.base_imponible + i.valor), 0) {join}",
        }

    def _propina_sql(self) -> str:
        return "c.propina"

    def _orden_reporte(self) -> str:
        return f"c.{self.tablas.campo_fecha} DESC, {self._num_sql()} DESC"

    def reporte(self, filtros: DocumentoFiltros, page: int = 1, limit: int = 20) -> list[DocumentoReporteRow]:
        columnas = self._columnas_reporte()
        where, params = self._where(filtros)
        seleccion = ", ".join(f"{expr} AS {nombre}" for nombre, expr in columnas)
        sql = f"""
            SELECT {seleccion}
            FROM {self.tablas.cab} c
            JOIN empresas e ON c.empresa = e.id
            JOIN cat_ambientes a ON a.codigo = c.ambiente
            {where}
            ORDER BY {self._orden_reporte()}
            LIMIT %s OFFSET %s
        """
        limit = max(1, int(limit))
        offset = (max(1, int(page)) - 1) * limit
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, [*params, limit, offset])
                nombres = [d[0] for d in cur.description]
                return [DocumentoReporteRow({n: self._valor(v) for n, v in zip(nombres, fila)}) for fila in cur.fetchall()]

    @staticmethod
    def _valor(v: Any) -> Any:
        from decimal import Decimal

        return float(v) if isinstance(v, Decimal) else v

    def contar(self, filtros: DocumentoFiltros) -> int:
        where, params = self._where(filtros)
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""SELECT COUNT(*) FROM {self.tablas.cab} c JOIN empresas e ON c.empresa = e.id
                        JOIN cat_ambientes a ON a.codigo = c.ambiente {where}""",
                    params,
                )
                return int(cur.fetchone()[0])

    def sumar_columnas(self, filtros: DocumentoFiltros, columnas: tuple[str, ...]) -> dict[str, float]:
        disponibles = dict(self._columnas_reporte())
        pedidas = [c for c in columnas if c in disponibles]
        if not pedidas:
            return {}
        where, params = self._where(filtros)
        seleccion = ", ".join(f"COALESCE(SUM({disponibles[c]}), 0)" for c in pedidas)
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    f"""SELECT {seleccion} FROM {self.tablas.cab} c JOIN empresas e ON c.empresa = e.id
                        JOIN cat_ambientes a ON a.codigo = c.ambiente {where}""",
                    params,
                )
                fila = cur.fetchone()
        return {c: float(v or 0) for c, v in zip(pedidas, fila)}

    def totales(self, filtros: DocumentoFiltros) -> DocumentoTotales:
        columnas = self._columnas_totales()
        where, params = self._where(filtros)
        seleccion = ", ".join(f"COALESCE(SUM({expr}), 0)" for _, expr in columnas)
        sql = f"SELECT {seleccion} FROM {self.tablas.cab} c JOIN empresas e ON c.empresa = e.id {where}"
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                fila = cur.fetchone()
        return DocumentoTotales({n: float(v or 0) for (n, _), v in zip(columnas, fila)})
