from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.application.catalogos.ports.catalogos_repository import (
    CatalogoEntity,
    CatalogoListResult,
    CatalogoNombre,
    CatalogosRepository,
)
from src.application.empresas.ports.empresas_repository import EmpresasRepository
from src.application.establecimientos.ports.establecimientos_repository import (
    EstablecimientosRepository,
)
from src.application.puntos_emision.ports.puntos_emision_repository import (
    PuntosEmisionRepository,
)
from src.domain.catalogos.entities.catalogos import (
    CatAmbiente,
    CatCodigoSustento,
    CatDocumentoSustento,
    CatFormaPago,
    CatImpuesto,
    CatImpuestoRetencion,
    CatRetencionIsd,
    CatRetencionIva,
    CatRetencionIvaPreRenta,
    CatRetencionRenta,
    CatTarifaIce,
    CatTarifaIva,
    CatTipoComprobante,
    CatTipoEmision,
    CatTipoIdentificacion,
)
from src.domain.catalogos.value_objects import (
    CodigoEnteroCatalogo,
    CodigoTarifaCatalogo,
    CodigoTextoCatalogo,
    PorcentajeCatalogo,
    TextoCatalogo,
)
from src.domain.empresas.entities.empresa import Empresa
from src.domain.empresas.value_objects.archivos import FirmaElectronicaEmpresa, LogoEmpresa
from src.domain.empresas.value_objects.correo import CorreoEmpresa
from src.domain.empresas.value_objects.direccion_matriz import DireccionMatrizEmpresa
from src.domain.empresas.value_objects.identificadores import (
    AgenteRetencionEmpresa,
    ContribuyenteEspecialEmpresa,
)
from src.domain.empresas.value_objects.nombre_comercial import NombreComercialEmpresa
from src.domain.empresas.value_objects.regimen_texto import RegimenEmpresa
from src.domain.empresas.value_objects.razon_social import RazonSocialEmpresa
from src.domain.empresas.value_objects.regimen import (
    ContribuyenteRimpeEmpresa,
    GranContribuyenteEmpresa,
    ObligadoContabilidadEmpresa,
)
from src.domain.empresas.value_objects.ruc import Ruc as EmpresaRuc
from src.domain.empresas.value_objects.telefono import TelefonoEmpresa
from src.domain.errors.domain_errors import DomainValidationError
from src.domain.errors.domain_errors import EntityNotFoundError
from src.domain.establecimientos.entities.establecimiento import Establecimiento as EmpresaEstablecimiento
from src.domain.establecimientos.value_objects.alias import AliasEstablecimiento
from src.domain.establecimientos.value_objects.codigo import CodigoEstablecimiento
from src.domain.establecimientos.value_objects.direccion import DireccionEstablecimiento
from src.domain.puntos_emision.entities.punto_emision import SECUENCIAL_MAXIMO, TIPOS_SECUENCIAL
from src.domain.puntos_emision.entities.punto_emision import PuntoEmision as PuntoEmisionEntity
from src.domain.puntos_emision.value_objects.ambiente import AmbientePuntoEmision
from src.domain.puntos_emision.value_objects.codigo import CodigoPuntoEmision
from src.domain.puntos_emision.value_objects.info_adicional import InfoAdicionalPuntoEmision
from src.domain.puntos_emision.value_objects.secuenciales import SecuencialPuntoEmision

try:
    import psycopg2
    from psycopg2.extras import Json
except Exception:  # pragma: no cover
    psycopg2 = None
    Json = None


@dataclass(frozen=True)
class PgConnectionConfig:
    host: str
    port: int
    dbname: str
    user: str
    password: str


def _normalize_generic_page(page: int | None) -> int:
    try:
        page_number = int(page) if page is not None else 1
    except (TypeError, ValueError):
        page_number = 1
    return page_number if page_number > 0 else 1


class PgEmpresasRepository(EmpresasRepository):
    def __init__(self, config: PgConnectionConfig) -> None:
        if psycopg2 is None:
            raise RuntimeError(
                "psycopg2 no está instalado. Instala psycopg2-binary para usar PgEmpresasRepository."
            )
        self._config = config

    def _connect(self):
        return psycopg2.connect(
            host=self._config.host,
            port=self._config.port,
            dbname=self._config.dbname,
            user=self._config.user,
            password=self._config.password,
        )

    def upsert(self, empresa: Empresa) -> tuple[Empresa, bool]:
        payload = self._to_record(empresa)
        sql = """
            INSERT INTO empresas (
                ruc, razon_social, direccion_matriz, firma_elec, logo, telefono,
                correo, nombre_comercial, contribuyente_especial, obligado_contabilidad,
                contribuyente_rimpe, agente_retencion, gran_contribuyente, regimen, firma_vence
            ) VALUES (
                %(ruc)s, %(razon_social)s, %(direccion_matriz)s, %(firma_elec)s, %(logo)s, %(telefono)s,
                %(correo)s, %(nombre_comercial)s, %(contribuyente_especial)s, %(obligado_contabilidad)s,
                %(contribuyente_rimpe)s, %(agente_retencion)s, %(gran_contribuyente)s, %(regimen)s, %(firma_vence)s
            )
            ON CONFLICT (ruc) DO UPDATE SET
                razon_social = EXCLUDED.razon_social,
                direccion_matriz = EXCLUDED.direccion_matriz,
                firma_elec = EXCLUDED.firma_elec,
                logo = EXCLUDED.logo,
                telefono = EXCLUDED.telefono,
                correo = EXCLUDED.correo,
                nombre_comercial = EXCLUDED.nombre_comercial,
                contribuyente_especial = EXCLUDED.contribuyente_especial,
                obligado_contabilidad = EXCLUDED.obligado_contabilidad,
                contribuyente_rimpe = EXCLUDED.contribuyente_rimpe,
                agente_retencion = EXCLUDED.agente_retencion,
                gran_contribuyente = EXCLUDED.gran_contribuyente,
                regimen = EXCLUDED.regimen,
                firma_vence = EXCLUDED.firma_vence
            RETURNING
                id, ruc, razon_social, direccion_matriz, firma_elec, logo, telefono,
                correo, nombre_comercial, contribuyente_especial, obligado_contabilidad,
                contribuyente_rimpe, agente_retencion, gran_contribuyente, regimen, firma_vence, firma_clave_cifrada,
                (xmax = 0) AS inserted;
        """
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, payload)
                row = cursor.fetchone()
                columns = [desc[0] for desc in cursor.description]
            conn.commit()
        record = dict(zip(columns, row))
        inserted = bool(record.pop("inserted"))
        return self._to_entity(record), inserted

    def obtener(self, id: int | None = None, ruc: str | None = None) -> Empresa | None:
        if id is None and ruc is None:
            return None

        if id is not None:
            where_sql = "WHERE id = %s"
            params: list[object] = [id]
        else:
            where_sql = "WHERE ruc = %s"
            params = [ruc]

        sql = f"""
            SELECT
                id, ruc, razon_social, direccion_matriz, firma_elec, logo, telefono,
                correo, nombre_comercial, contribuyente_especial, obligado_contabilidad,
                contribuyente_rimpe, agente_retencion, gran_contribuyente, regimen, firma_vence, firma_clave_cifrada
            FROM empresas
            {where_sql}
            LIMIT 1
        """
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                row = cursor.fetchone()
                if row is None:
                    return None
                columns = [desc[0] for desc in cursor.description]
        return self._to_entity(dict(zip(columns, row)))

    def listar(
        self,
        page: int = 1,
        limit: int = 20,
        ruc: str | None = None,
        razon_social: str | None = None,
        direccion_matriz: str | None = None,
        correo: str | None = None,
        telefono: str | None = None,
        nombre_comercial: str | None = None,
        contribuyente_especial: str | None = None,
        obligado_contabilidad: str | None = None,
        contribuyente_rimpe: str | None = None,
        agente_retencion: int | None = None,
        gran_contribuyente: str | None = None,
    ) -> list[Empresa]:
        page_number = _normalize_generic_page(page)
        limit = max(1, int(limit))
        offset = (page_number - 1) * limit

        where_sql, params = self._build_where_empresas(
            ruc=ruc,
            razon_social=razon_social,
            direccion_matriz=direccion_matriz,
            correo=correo,
            telefono=telefono,
            nombre_comercial=nombre_comercial,
            contribuyente_especial=contribuyente_especial,
            obligado_contabilidad=obligado_contabilidad,
            contribuyente_rimpe=contribuyente_rimpe,
            agente_retencion=agente_retencion,
            gran_contribuyente=gran_contribuyente,
        )
        sql = f"""
            SELECT
                id, ruc, razon_social, direccion_matriz, firma_elec, logo, telefono,
                correo, nombre_comercial, contribuyente_especial, obligado_contabilidad,
                contribuyente_rimpe, agente_retencion, gran_contribuyente, regimen, firma_vence, firma_clave_cifrada
            FROM empresas
            {where_sql}
            ORDER BY id DESC
            LIMIT %s OFFSET %s
        """
        params.extend([limit, offset])
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                rows = cursor.fetchall()
                if not rows:
                    return []
                columns = [desc[0] for desc in cursor.description]
        return [self._to_entity(dict(zip(columns, row))) for row in rows]

    def contar(
        self,
        ruc: str | None = None,
        razon_social: str | None = None,
        direccion_matriz: str | None = None,
        correo: str | None = None,
        telefono: str | None = None,
        nombre_comercial: str | None = None,
        contribuyente_especial: str | None = None,
        obligado_contabilidad: str | None = None,
        contribuyente_rimpe: str | None = None,
        agente_retencion: int | None = None,
        gran_contribuyente: str | None = None,
    ) -> int:
        where_sql, params = self._build_where_empresas(
            ruc=ruc,
            razon_social=razon_social,
            direccion_matriz=direccion_matriz,
            correo=correo,
            telefono=telefono,
            nombre_comercial=nombre_comercial,
            contribuyente_especial=contribuyente_especial,
            obligado_contabilidad=obligado_contabilidad,
            contribuyente_rimpe=contribuyente_rimpe,
            agente_retencion=agente_retencion,
            gran_contribuyente=gran_contribuyente,
        )
        sql = f"SELECT COUNT(*) FROM empresas {where_sql}"
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                row = cursor.fetchone()
                return int(row[0]) if row else 0

    def asegurar_esquema(self) -> None:
        """Agrega empresas.firma_clave_cifrada a una base creada antes de esa columna (misma sentencia que
        db/migraciones/2026-12-18-firma-clave-cifrada.sql). Solo ejecuta el ALTER si la columna falta."""
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """SELECT 1 FROM information_schema.columns
                       WHERE table_schema = current_schema() AND table_name = 'empresas'
                         AND column_name = 'firma_clave_cifrada'"""
                )
                if cursor.fetchone() is not None:
                    return
                try:
                    cursor.execute("ALTER TABLE empresas ADD COLUMN IF NOT EXISTS firma_clave_cifrada text")
                except psycopg2.Error:
                    raise RuntimeError(
                        "Falta la columna empresas.firma_clave_cifrada y el usuario de la base no puede crearla: "
                        "ejecute db/migraciones/2026-12-18-firma-clave-cifrada.sql con un usuario con permisos."
                    ) from None
            conn.commit()

    def reemplazar_clave_firma(self, id: int, actual: str, nueva: str) -> bool:
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "UPDATE empresas SET firma_clave_cifrada = %s WHERE id = %s AND firma_clave_cifrada = %s",
                    (nueva, id, actual),
                )
                cambiadas = cursor.rowcount
            conn.commit()
        return cambiadas == 1

    def guardar_clave_firma(self, id: int, clave_cifrada: str | None) -> None:
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute("UPDATE empresas SET firma_clave_cifrada = %s WHERE id = %s", (clave_cifrada, id))
                actualizadas = cursor.rowcount
            conn.commit()
        if actualizadas == 0:
            raise EntityNotFoundError("Empresa", id)

    def eliminar(self, id: int | None = None, ruc: str | None = None) -> None:
        if id is None and ruc is None:
            raise EntityNotFoundError("Empresa", None)

        if id is not None:
            sql = "DELETE FROM empresas WHERE id = %s"
            key = id
            params = (id,)
        else:
            sql = "DELETE FROM empresas WHERE ruc = %s"
            key = ruc
            params = (ruc,)

        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, params)
                if cursor.rowcount == 0:
                    raise EntityNotFoundError("Empresa", key)
            conn.commit()

    @staticmethod
    def _to_record(empresa: Empresa) -> dict[str, object]:
        return {
            "id": empresa.id,
            "ruc": str(empresa.ruc),
            "razon_social": str(empresa.razon_social),
            "direccion_matriz": str(empresa.direccion_matriz),
            "firma_elec": str(empresa.firma_elec),
            "logo": str(empresa.logo),
            "telefono": str(empresa.telefono) if empresa.telefono is not None else None,
            "correo": str(empresa.correo) if empresa.correo is not None else None,
            "nombre_comercial": str(empresa.nombre_comercial)
            if empresa.nombre_comercial is not None
            else None,
            "contribuyente_especial": str(empresa.contribuyente_especial)
            if empresa.contribuyente_especial is not None
            else None,
            "obligado_contabilidad": str(empresa.obligado_contabilidad)
            if empresa.obligado_contabilidad is not None
            else None,
            "contribuyente_rimpe": str(empresa.contribuyente_rimpe)
            if empresa.contribuyente_rimpe is not None
            else None,
            "agente_retencion": empresa.agente_retencion.valor
            if empresa.agente_retencion is not None
            else None,
            "gran_contribuyente": str(empresa.gran_contribuyente)
            if empresa.gran_contribuyente is not None
            else None,
            "regimen": str(empresa.regimen) if empresa.regimen is not None else None,
            "firma_vence": empresa.firma_vence,
        }

    @staticmethod
    def _to_entity(record: dict[str, object]) -> Empresa:
        return Empresa(
            id=int(record["id"]) if record["id"] is not None else None,
            ruc=EmpresaRuc(record["ruc"]),
            razon_social=RazonSocialEmpresa(record["razon_social"]),
            direccion_matriz=DireccionMatrizEmpresa(record["direccion_matriz"]),
            firma_elec=FirmaElectronicaEmpresa(record["firma_elec"]),
            logo=LogoEmpresa(record["logo"]),
            telefono=TelefonoEmpresa(record["telefono"]) if record["telefono"] is not None else None,
            correo=CorreoEmpresa(record["correo"]) if record["correo"] is not None else None,
            nombre_comercial=NombreComercialEmpresa(record["nombre_comercial"])
            if record["nombre_comercial"] is not None
            else None,
            contribuyente_especial=ContribuyenteEspecialEmpresa(record["contribuyente_especial"])
            if record["contribuyente_especial"] is not None
            else None,
            obligado_contabilidad=ObligadoContabilidadEmpresa(record["obligado_contabilidad"])
            if record["obligado_contabilidad"] is not None
            else None,
            contribuyente_rimpe=ContribuyenteRimpeEmpresa(record["contribuyente_rimpe"])
            if record["contribuyente_rimpe"] is not None
            else None,
            agente_retencion=AgenteRetencionEmpresa(int(record["agente_retencion"]))
            if record["agente_retencion"] is not None
            else None,
            gran_contribuyente=GranContribuyenteEmpresa(record["gran_contribuyente"])
            if record["gran_contribuyente"] is not None
            else None,
            regimen=RegimenEmpresa(record["regimen"]) if record.get("regimen") is not None else None,
            firma_vence=record.get("firma_vence"),
            firma_clave_cifrada=record.get("firma_clave_cifrada"),
        )

    @staticmethod
    def _build_where_empresas(
        *,
        ruc: str | None = None,
        razon_social: str | None = None,
        direccion_matriz: str | None = None,
        correo: str | None = None,
        telefono: str | None = None,
        nombre_comercial: str | None = None,
        contribuyente_especial: str | None = None,
        obligado_contabilidad: str | None = None,
        contribuyente_rimpe: str | None = None,
        agente_retencion: int | None = None,
        gran_contribuyente: str | None = None,
    ) -> tuple[str, list[object]]:
        where_clauses: list[str] = []
        params: list[object] = []

        if ruc is not None:
            where_clauses.append("ruc = %s")
            params.append(ruc)
        if razon_social is not None:
            where_clauses.append("razon_social = %s")
            params.append(razon_social)
        if direccion_matriz is not None:
            where_clauses.append("direccion_matriz = %s")
            params.append(direccion_matriz)
        if correo is not None:
            where_clauses.append("correo = %s")
            params.append(correo)
        if telefono is not None:
            where_clauses.append("telefono = %s")
            params.append(telefono)
        if nombre_comercial is not None:
            where_clauses.append("nombre_comercial = %s")
            params.append(nombre_comercial)
        if contribuyente_especial is not None:
            where_clauses.append("contribuyente_especial = %s")
            params.append(contribuyente_especial)
        if obligado_contabilidad is not None:
            where_clauses.append("obligado_contabilidad = %s")
            params.append(obligado_contabilidad)
        if contribuyente_rimpe is not None:
            where_clauses.append("contribuyente_rimpe = %s")
            params.append(contribuyente_rimpe)
        if agente_retencion is not None:
            where_clauses.append("agente_retencion = %s")
            params.append(agente_retencion)
        if gran_contribuyente is not None:
            where_clauses.append("gran_contribuyente = %s")
            params.append(gran_contribuyente)

        if not where_clauses:
            return "", params
        return f"WHERE {' AND '.join(where_clauses)}", params


class PgEstablecimientosRepository(EstablecimientosRepository):
    def __init__(self, config: PgConnectionConfig) -> None:
        if psycopg2 is None:
            raise RuntimeError(
                "psycopg2 no está instalado. Instala psycopg2-binary para usar PgEstablecimientosRepository."
            )
        self._config = config

    def _connect(self):
        return psycopg2.connect(
            host=self._config.host,
            port=self._config.port,
            dbname=self._config.dbname,
            user=self._config.user,
            password=self._config.password,
        )

    def upsert(self, establecimiento: EmpresaEstablecimiento) -> tuple[EmpresaEstablecimiento, bool]:
        try:
            return self._guardar(establecimiento)
        except psycopg2.errors.UniqueViolation as exc:
            raise DomainValidationError("Ya existe un establecimiento con ese código en la empresa.") from exc

    def _guardar(self, establecimiento: EmpresaEstablecimiento) -> tuple[EmpresaEstablecimiento, bool]:
        payload = self._to_record(establecimiento)
        # Con id se actualiza esa fila (puede cambiar el codigo); el ON CONFLICT solo cubre la clave natural.
        if establecimiento.id is not None:
            sql_id = """
                UPDATE establecimientos SET
                    establecimiento = %(establecimiento)s,
                    alias = %(alias)s,
                    direccion = %(direccion)s,
                    activo = %(activo)s
                WHERE id = %(id)s
                RETURNING id, id_empresa, establecimiento, alias, direccion, activo;
            """
            with self._connect() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(sql_id, payload)
                    row = cursor.fetchone()
                    columns = [desc[0] for desc in cursor.description]
                conn.commit()
            if row is not None:
                return self._to_entity(dict(zip(columns, row))), False
        sql = """
            INSERT INTO establecimientos (id_empresa, establecimiento, alias, direccion, activo)
            VALUES (%(id_empresa)s, %(establecimiento)s, %(alias)s, %(direccion)s, %(activo)s)
            ON CONFLICT (id_empresa, establecimiento) DO UPDATE SET
                alias = EXCLUDED.alias,
                direccion = EXCLUDED.direccion,
                activo = EXCLUDED.activo
            RETURNING id, id_empresa, establecimiento, alias, direccion, activo, (xmax = 0) AS inserted;
        """
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, payload)
                row = cursor.fetchone()
                columns = [desc[0] for desc in cursor.description]
            conn.commit()
        record = dict(zip(columns, row))
        inserted = bool(record.pop("inserted"))
        return self._to_entity(record), inserted

    def obtener(
        self,
        id: int | None = None,
        id_empresa: int | None = None,
        establecimiento: str | None = None,
    ) -> EmpresaEstablecimiento | None:
        if id is None and (id_empresa is None or establecimiento is None):
            return None

        if id is not None:
            where_sql = "WHERE id = %s"
            params: list[object] = [id]
        else:
            where_sql = "WHERE id_empresa = %s AND establecimiento = %s"
            params = [id_empresa, establecimiento]

        sql = f"""
            SELECT id, id_empresa, establecimiento, alias, direccion, activo
            FROM establecimientos
            {where_sql}
            LIMIT 1
        """
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                row = cursor.fetchone()
                if row is None:
                    return None
                columns = [desc[0] for desc in cursor.description]
        return self._to_entity(dict(zip(columns, row)))

    def listar(
        self,
        page: int = 1,
        limit: int = 20,
        id_empresa: int | None = None,
        establecimiento: str | None = None,
        alias: str | None = None,
        direccion: str | None = None,
    ) -> list[EmpresaEstablecimiento]:
        page_number = _normalize_generic_page(page)
        limit = max(1, int(limit))
        offset = (page_number - 1) * limit

        where_sql, params = self._build_where_establecimientos(
            id_empresa=id_empresa,
            establecimiento=establecimiento,
            alias=alias,
            direccion=direccion,
        )
        sql = f"""
            SELECT id, id_empresa, establecimiento, alias, direccion, activo
            FROM establecimientos
            {where_sql}
            ORDER BY id DESC
            LIMIT %s OFFSET %s
        """
        params.extend([limit, offset])
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                rows = cursor.fetchall()
                if not rows:
                    return []
                columns = [desc[0] for desc in cursor.description]
        return [self._to_entity(dict(zip(columns, row))) for row in rows]

    def contar(
        self,
        id_empresa: int | None = None,
        establecimiento: str | None = None,
        alias: str | None = None,
        direccion: str | None = None,
    ) -> int:
        where_sql, params = self._build_where_establecimientos(
            id_empresa=id_empresa,
            establecimiento=establecimiento,
            alias=alias,
            direccion=direccion,
        )
        sql = f"SELECT COUNT(*) FROM establecimientos {where_sql}"
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                row = cursor.fetchone()
                return int(row[0]) if row else 0

    def eliminar(
        self,
        id: int | None = None,
        id_empresa: int | None = None,
        establecimiento: str | None = None,
    ) -> None:
        if id is None and (id_empresa is None or establecimiento is None):
            raise EntityNotFoundError("Establecimiento", None)

        if id is not None:
            sql = "DELETE FROM establecimientos WHERE id = %s"
            key = id
            params = (id,)
        else:
            sql = "DELETE FROM establecimientos WHERE id_empresa = %s AND establecimiento = %s"
            key = (id_empresa, establecimiento)
            params = (id_empresa, establecimiento)

        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, params)
                if cursor.rowcount == 0:
                    raise EntityNotFoundError("Establecimiento", key)
            conn.commit()

    @staticmethod
    def _to_record(establecimiento: EmpresaEstablecimiento) -> dict[str, object]:
        return {
            "id": establecimiento.id,
            "id_empresa": establecimiento.id_empresa,
            "establecimiento": str(establecimiento.establecimiento),
            "alias": str(establecimiento.alias),
            "direccion": str(establecimiento.direccion),
            "activo": establecimiento.activo,
        }

    @staticmethod
    def _to_entity(record: dict[str, object]) -> EmpresaEstablecimiento:
        return EmpresaEstablecimiento(
            id=int(record["id"]) if record["id"] is not None else None,
            id_empresa=int(record["id_empresa"]),
            establecimiento=CodigoEstablecimiento(record["establecimiento"]),
            alias=AliasEstablecimiento(record["alias"]),
            direccion=DireccionEstablecimiento(record["direccion"]),
            activo=bool(record["activo"]),
        )

    @staticmethod
    def _build_where_establecimientos(
        *,
        id_empresa: int | None = None,
        establecimiento: str | None = None,
        alias: str | None = None,
        direccion: str | None = None,
    ) -> tuple[str, list[object]]:
        where_clauses: list[str] = []
        params: list[object] = []

        if id_empresa is not None:
            where_clauses.append("id_empresa = %s")
            params.append(id_empresa)
        if establecimiento is not None:
            where_clauses.append("establecimiento = %s")
            params.append(establecimiento)
        if alias is not None:
            where_clauses.append("alias = %s")
            params.append(alias)
        if direccion is not None:
            where_clauses.append("direccion = %s")
            params.append(direccion)

        if not where_clauses:
            return "", params
        return f"WHERE {' AND '.join(where_clauses)}", params


class PgPuntosEmisionRepository(PuntosEmisionRepository):
    def __init__(self, config: PgConnectionConfig) -> None:
        if psycopg2 is None:
            raise RuntimeError(
                "psycopg2 no está instalado. Instala psycopg2-binary para usar PgPuntosEmisionRepository."
            )
        self._config = config

    def _connect(self):
        return psycopg2.connect(
            host=self._config.host,
            port=self._config.port,
            dbname=self._config.dbname,
            user=self._config.user,
            password=self._config.password,
        )

    def upsert(self, punto_emision: PuntoEmisionEntity) -> tuple[PuntoEmisionEntity, bool]:
        try:
            return self._guardar(punto_emision)
        except psycopg2.errors.UniqueViolation as exc:
            raise DomainValidationError(
                "Ya existe un punto de emisión con ese código en el establecimiento y ambiente."
            ) from exc

    def _guardar(self, punto_emision: PuntoEmisionEntity) -> tuple[PuntoEmisionEntity, bool]:
        payload = self._to_record(punto_emision)
        # La unicidad es (id_establecimiento, punto_emision, ambiente) pero se busca el punto y se hace
        # UPDATE o INSERT, como hacia el backend anterior; la restriccion cubre la carrera entre dos altas.
        cols = (
            "id, id_establecimiento, punto_emision, factura, nota_deb, nota_cred, comp_ret, "
            "liq_com, guia_rem, activo, ambiente, info_adicional"
        )
        with self._connect() as conn:
            with conn.cursor() as cursor:
                existente = None
                # Con id se actualiza esa fila (puede cambiar el codigo); si no existe, por la clave natural.
                if punto_emision.id is not None:
                    cursor.execute("SELECT id FROM puntos_emision WHERE id = %(id)s", payload)
                    existente = cursor.fetchone()
                if not existente:
                    cursor.execute(
                        "SELECT id FROM puntos_emision "
                        "WHERE id_establecimiento = %(id_establecimiento)s AND punto_emision = %(punto_emision)s "
                        "AND ambiente = %(ambiente)s ORDER BY id LIMIT 1",
                        payload,
                    )
                    existente = cursor.fetchone()
                if existente:
                    payload["id_existente"] = existente[0]
                    # GREATEST: un secuencial nunca baja, ni siquiera si otro proceso emitio entre la lectura y la
                    # escritura.
                    cursor.execute(
                        f"""
                        UPDATE puntos_emision SET
                            punto_emision = %(punto_emision)s,
                            factura = GREATEST(factura, %(factura)s),
                            nota_deb = GREATEST(nota_deb, %(nota_deb)s),
                            nota_cred = GREATEST(nota_cred, %(nota_cred)s),
                            comp_ret = GREATEST(comp_ret, %(comp_ret)s),
                            liq_com = GREATEST(liq_com, %(liq_com)s),
                            guia_rem = GREATEST(guia_rem, %(guia_rem)s),
                            activo = %(activo)s,
                            info_adicional = %(info_adicional)s
                        WHERE id = %(id_existente)s
                        RETURNING {cols}, false AS inserted
                        """,
                        payload,
                    )
                else:
                    cursor.execute(
                        f"""
                        INSERT INTO puntos_emision (
                            id_establecimiento, punto_emision, factura, nota_deb, nota_cred, comp_ret,
                            liq_com, guia_rem, activo, ambiente, info_adicional
                        ) VALUES (
                            %(id_establecimiento)s, %(punto_emision)s, %(factura)s, %(nota_deb)s, %(nota_cred)s,
                            %(comp_ret)s, %(liq_com)s, %(guia_rem)s, %(activo)s, %(ambiente)s, %(info_adicional)s
                        )
                        RETURNING {cols}, true AS inserted
                        """,
                        payload,
                    )
                row = cursor.fetchone()
                columns = [desc[0] for desc in cursor.description]
            conn.commit()
        record = dict(zip(columns, row))
        inserted = bool(record.pop("inserted"))
        return self._to_entity(record), inserted

    def obtener(
        self,
        id: int | None = None,
        id_establecimiento: int | None = None,
        punto_emision: str | None = None,
        ambiente: int | None = None,
    ) -> PuntoEmisionEntity | None:
        if id is None and (id_establecimiento is None or punto_emision is None):
            return None

        if id is not None:
            where_sql = "WHERE id = %s"
            params: list[object] = [id]
        else:
            where_sql = "WHERE id_establecimiento = %s AND punto_emision = %s"
            params = [id_establecimiento, punto_emision]
            if ambiente is not None:
                where_sql += " AND ambiente = %s"
                params.append(ambiente)

        sql = f"""
            SELECT
                id, id_establecimiento, punto_emision, factura, nota_deb, nota_cred, comp_ret,
                liq_com, guia_rem, activo, ambiente, info_adicional
            FROM puntos_emision
            {where_sql}
            LIMIT 1
        """
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                row = cursor.fetchone()
                if row is None:
                    return None
                columns = [desc[0] for desc in cursor.description]
        return self._to_entity(dict(zip(columns, row)))

    def listar(
        self,
        page: int = 1,
        limit: int = 20,
        id_establecimiento: int | None = None,
        punto_emision: str | None = None,
        activo: bool | None = None,
        ambiente: int | None = None,
        info_adicional: str | None = None,
    ) -> list[PuntoEmisionEntity]:
        page_number = _normalize_generic_page(page)
        limit = max(1, int(limit))
        offset = (page_number - 1) * limit

        where_sql, params = self._build_where_puntos_emision(
            id_establecimiento=id_establecimiento,
            punto_emision=punto_emision,
            activo=activo,
            ambiente=ambiente,
            info_adicional=info_adicional,
        )
        sql = f"""
            SELECT
                id, id_establecimiento, punto_emision, factura, nota_deb, nota_cred, comp_ret,
                liq_com, guia_rem, activo, ambiente, info_adicional
            FROM puntos_emision
            {where_sql}
            ORDER BY id DESC
            LIMIT %s OFFSET %s
        """
        params.extend([limit, offset])
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                rows = cursor.fetchall()
                if not rows:
                    return []
                columns = [desc[0] for desc in cursor.description]
        return [self._to_entity(dict(zip(columns, row))) for row in rows]

    def contar(
        self,
        id_establecimiento: int | None = None,
        punto_emision: str | None = None,
        activo: bool | None = None,
        ambiente: int | None = None,
        info_adicional: str | None = None,
    ) -> int:
        where_sql, params = self._build_where_puntos_emision(
            id_establecimiento=id_establecimiento,
            punto_emision=punto_emision,
            activo=activo,
            ambiente=ambiente,
            info_adicional=info_adicional,
        )
        sql = f"SELECT COUNT(*) FROM puntos_emision {where_sql}"
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                row = cursor.fetchone()
                return int(row[0]) if row else 0

    def eliminar(
        self,
        id: int | None = None,
        id_establecimiento: int | None = None,
        punto_emision: str | None = None,
    ) -> None:
        if id is None and (id_establecimiento is None or punto_emision is None):
            raise EntityNotFoundError("PuntoEmision", None)

        if id is not None:
            sql = "DELETE FROM puntos_emision WHERE id = %s"
            key = id
            params = (id,)
        else:
            sql = "DELETE FROM puntos_emision WHERE id_establecimiento = %s AND punto_emision = %s"
            key = (id_establecimiento, punto_emision)
            params = (id_establecimiento, punto_emision)

        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, params)
                if cursor.rowcount == 0:
                    raise EntityNotFoundError("PuntoEmision", key)
            conn.commit()

    def reservar_secuencial(self, id: int, tipo: str) -> int:
        # El nombre de la columna sale de una lista cerrada, nunca del texto recibido.
        if not isinstance(tipo, str) or tipo not in TIPOS_SECUENCIAL:
            raise DomainValidationError("El tipo de secuencial no existe.")
        columna = next(c for c in TIPOS_SECUENCIAL if c == tipo)
        # Una sola sentencia: la base bloquea la fila mientras suma, asi dos reservas nunca reciben el mismo numero.
        sql = (
            f"UPDATE puntos_emision SET {columna} = {columna} + 1 "
            f"WHERE id = %s AND {columna} < %s RETURNING {columna}"
        )
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, (id, SECUENCIAL_MAXIMO))
                fila = cursor.fetchone()
                if fila is not None:
                    conn.commit()
                    return int(fila[0])
                cursor.execute(f"SELECT {columna} FROM puntos_emision WHERE id = %s", (id,))
                existente = cursor.fetchone()
        if existente is None:
            raise EntityNotFoundError("PuntoEmision", id)
        raise DomainValidationError("Se agotó la numeración de este punto de emisión.")

    @staticmethod
    def _to_record(punto_emision: PuntoEmisionEntity) -> dict[str, object]:
        return {
            "id": punto_emision.id,
            "id_establecimiento": punto_emision.id_establecimiento,
            "punto_emision": str(punto_emision.punto_emision),
            "factura": punto_emision.factura.valor,
            "nota_deb": punto_emision.nota_deb.valor,
            "nota_cred": punto_emision.nota_cred.valor,
            "comp_ret": punto_emision.comp_ret.valor,
            "liq_com": punto_emision.liq_com.valor,
            "guia_rem": punto_emision.guia_rem.valor,
            "activo": punto_emision.activo,
            "ambiente": punto_emision.ambiente.valor,
            "info_adicional": str(punto_emision.info_adicional)
            if punto_emision.info_adicional is not None
            else None,
        }

    @staticmethod
    def _to_entity(record: dict[str, object]) -> PuntoEmisionEntity:
        return PuntoEmisionEntity(
            id=int(record["id"]) if record["id"] is not None else None,
            id_establecimiento=int(record["id_establecimiento"]),
            punto_emision=CodigoPuntoEmision(record["punto_emision"]),
            factura=SecuencialPuntoEmision(int(record["factura"])),
            nota_deb=SecuencialPuntoEmision(int(record["nota_deb"])),
            nota_cred=SecuencialPuntoEmision(int(record["nota_cred"])),
            comp_ret=SecuencialPuntoEmision(int(record["comp_ret"])),
            liq_com=SecuencialPuntoEmision(int(record["liq_com"])),
            guia_rem=SecuencialPuntoEmision(int(record["guia_rem"])),
            activo=bool(record["activo"]),
            ambiente=AmbientePuntoEmision(int(record["ambiente"])),
            info_adicional=InfoAdicionalPuntoEmision(record["info_adicional"])
            if record["info_adicional"] is not None
            else None,
        )

    @staticmethod
    def _build_where_puntos_emision(
        *,
        id_establecimiento: int | None = None,
        punto_emision: str | None = None,
        activo: bool | None = None,
        ambiente: int | None = None,
        info_adicional: str | None = None,
    ) -> tuple[str, list[object]]:
        where_clauses: list[str] = []
        params: list[object] = []

        if id_establecimiento is not None:
            where_clauses.append("id_establecimiento = %s")
            params.append(id_establecimiento)
        if punto_emision is not None:
            where_clauses.append("punto_emision = %s")
            params.append(punto_emision)
        if activo is not None:
            where_clauses.append("activo = %s")
            params.append(activo)
        if ambiente is not None:
            where_clauses.append("ambiente = %s")
            params.append(ambiente)
        if info_adicional is not None:
            where_clauses.append("info_adicional = %s")
            params.append(info_adicional)

        if not where_clauses:
            return "", params
        return f"WHERE {' AND '.join(where_clauses)}", params


_CATALOG_META: dict[CatalogoNombre, dict[str, Any]] = {
    "cat_ambientes": {
        "pk": "codigo",
        "columns": ["codigo", "nombre"],
    },
    "cat_codigo_sustento": {
        "pk": "codigo",
        "columns": ["codigo", "tipo", "cod_tipo_comprobante"],
    },
    "cat_documentos_sustento": {
        "pk": "codigo",
        "columns": ["codigo", "tipo", "transaccion", "sustento"],
    },
    "cat_formas_pago": {
        "pk": "codigo",
        "columns": ["codigo", "nombre"],
    },
    "cat_impuestos": {
        "pk": "codigo",
        "columns": ["codigo", "impuesto"],
    },
    "cat_impuestos_retencion": {
        "pk": "codigo",
        "columns": ["codigo", "descripcion"],
    },
    "cat_retencion_isd": {
        "pk": "codigo",
        "columns": ["codigo", "porcentaje", "descripcion"],
    },
    "cat_retencion_iva": {
        "pk": "codigo",
        "columns": ["codigo", "porcentaje", "descripcion"],
    },
    "cat_retencion_ivapre_renta": {
        "pk": "codigo",
        "columns": ["codigo", "porcentaje", "descripcion", "tarifa"],
    },
    "cat_retencion_renta": {
        "pk": "id",
        "columns": ["id", "descripcion", "porcentaje_desde", "porcentaje_hasta", "codigo"],
    },
    "cat_tarifa_ice": {
        "pk": "codigo",
        "columns": ["codigo", "descripcion", "tarifa_advalorem", "tarifa_especifica"],
    },
    "cat_tarifa_iva": {
        "pk": "codigo",
        "columns": ["codigo", "porcentaje", "descripcion"],
    },
    "cat_tipo_comprobantes": {
        "pk": "codigo",
        "columns": ["codigo", "nombre", "cod_portal_sri"],
    },
    "cat_tipo_emision": {
        "pk": "codigo",
        "columns": ["codigo", "descripcion"],
    },
    "cat_tipo_identificacion": {
        "pk": "codigo",
        "columns": ["codigo", "nombre"],
    },
}


class PgCatalogosRepository(CatalogosRepository):
    def __init__(self, config: PgConnectionConfig) -> None:
        if psycopg2 is None:
            raise RuntimeError(
                "psycopg2 no está instalado. Instala psycopg2-binary para usar PgCatalogosRepository."
            )
        self._config = config

    def _connect(self):
        return psycopg2.connect(
            host=self._config.host,
            port=self._config.port,
            dbname=self._config.dbname,
            user=self._config.user,
            password=self._config.password,
        )

    def crear(self, catalogo: CatalogoNombre, entidad: CatalogoEntity) -> CatalogoEntity:
        meta = _CATALOG_META[catalogo]
        pk = meta["pk"]
        columns: list[str] = meta["columns"]
        record = self._entity_to_record(catalogo, entidad)
        payload = self._prepare_payload(record)

        if catalogo == "cat_retencion_renta" and record.get("id") is None:
            insert_columns = [c for c in columns if c != "id"]
            insert_cols_sql = ", ".join(insert_columns)
            insert_vals_sql = ", ".join(["%s"] * len(insert_columns))
            sql = f"""
                INSERT INTO {catalogo} ({insert_cols_sql})
                VALUES ({insert_vals_sql})
                RETURNING {", ".join(columns)}
            """
            params = [payload[c] for c in insert_columns]
        else:
            insert_cols_sql = ", ".join(columns)
            insert_vals_sql = ", ".join(["%s"] * len(columns))
            update_columns = [c for c in columns if c != pk]
            update_sql = ", ".join([f"{c} = EXCLUDED.{c}" for c in update_columns])
            sql = f"""
                INSERT INTO {catalogo} ({insert_cols_sql})
                VALUES ({insert_vals_sql})
                ON CONFLICT ({pk}) DO UPDATE SET {update_sql}
                RETURNING {", ".join(columns)}
            """
            params = [payload[c] for c in columns]

        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                row = cursor.fetchone()
                columns_row = [d[0] for d in cursor.description]
            conn.commit()

        return self._record_to_entity(catalogo, dict(zip(columns_row, row)))

    def obtener(self, catalogo: CatalogoNombre, clave: int | str) -> CatalogoEntity | None:
        meta = _CATALOG_META[catalogo]
        pk = meta["pk"]
        columns = meta["columns"]
        sql = f"SELECT {', '.join(columns)} FROM {catalogo} WHERE {pk} = %s LIMIT 1"
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, (clave,))
                row = cursor.fetchone()
                if row is None:
                    return None
                columns_row = [d[0] for d in cursor.description]
        return self._record_to_entity(catalogo, dict(zip(columns_row, row)))

    def listar(
        self,
        catalogo: CatalogoNombre,
        filtros: dict[str, object] | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> CatalogoListResult:
        meta = _CATALOG_META[catalogo]
        columns: list[str] = meta["columns"]
        pk: str = meta["pk"]
        allowed = set(columns)

        page = max(1, int(page))
        limit = max(1, int(limit))
        offset = (page - 1) * limit

        where_clauses: list[str] = []
        params: list[object] = []
        for field, value in (filtros or {}).items():
            if value is None or field not in allowed:
                continue
            where_clauses.append(f"{field} = %s")
            params.append(value)

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        count_sql = f"SELECT COUNT(*) FROM {catalogo} {where_sql}"
        list_sql = f"""
            SELECT {", ".join(columns)}
            FROM {catalogo}
            {where_sql}
            ORDER BY {pk}
            LIMIT %s OFFSET %s
        """

        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(count_sql, tuple(params))
                total_row = cursor.fetchone()
                total = int(total_row[0]) if total_row else 0

                cursor.execute(list_sql, tuple(params + [limit, offset]))
                rows = cursor.fetchall()
                columns_row = [d[0] for d in cursor.description]

        items = [self._record_to_entity(catalogo, dict(zip(columns_row, row))) for row in rows]
        total_pages = (total + limit - 1) // limit if total else 0
        return CatalogoListResult(
            items=items,
            total=total,
            page=page,
            limit=limit,
            total_pages=total_pages,
        )

    def eliminar(self, catalogo: CatalogoNombre, clave: int | str) -> bool:
        pk = _CATALOG_META[catalogo]["pk"]
        sql = f"DELETE FROM {catalogo} WHERE {pk} = %s"
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, (clave,))
                deleted = cursor.rowcount > 0
            conn.commit()
        return deleted

    @staticmethod
    def _prepare_payload(record: dict[str, Any]) -> dict[str, Any]:
        payload = dict(record)
        if Json is not None:
            for key in ("cod_tipo_comprobante", "transaccion", "sustento"):
                if key in payload and payload[key] is not None:
                    payload[key] = Json(payload[key])
        return payload

    @staticmethod
    def _entity_to_record(catalogo: CatalogoNombre, entidad: CatalogoEntity) -> dict[str, Any]:
        if catalogo == "cat_ambientes":
            return {"codigo": entidad.codigo.valor, "nombre": entidad.nombre.valor}
        if catalogo == "cat_codigo_sustento":
            return {
                "codigo": entidad.codigo.valor,
                "tipo": entidad.tipo.valor,
                "cod_tipo_comprobante": entidad.cod_tipo_comprobante,
            }
        if catalogo == "cat_documentos_sustento":
            return {
                "codigo": entidad.codigo.valor,
                "tipo": entidad.tipo.valor,
                "transaccion": entidad.transaccion,
                "sustento": entidad.sustento,
            }
        if catalogo == "cat_formas_pago":
            return {"codigo": entidad.codigo.valor, "nombre": entidad.nombre.valor}
        if catalogo == "cat_impuestos":
            return {"codigo": entidad.codigo.valor, "impuesto": entidad.impuesto.valor}
        if catalogo == "cat_impuestos_retencion":
            return {"codigo": entidad.codigo.valor, "descripcion": entidad.descripcion.valor}
        if catalogo == "cat_retencion_isd":
            return {
                "codigo": entidad.codigo.valor,
                "porcentaje": entidad.porcentaje.valor,
                "descripcion": entidad.descripcion.valor,
            }
        if catalogo == "cat_retencion_iva":
            return {
                "codigo": entidad.codigo.valor,
                "porcentaje": entidad.porcentaje.valor,
                "descripcion": entidad.descripcion.valor,
            }
        if catalogo == "cat_retencion_ivapre_renta":
            return {
                "codigo": entidad.codigo.valor,
                "porcentaje": entidad.porcentaje.valor,
                "descripcion": entidad.descripcion.valor,
                "tarifa": entidad.tarifa,
            }
        if catalogo == "cat_retencion_renta":
            return {
                "id": entidad.id,
                "descripcion": entidad.descripcion.valor,
                "porcentaje_desde": entidad.porcentaje_desde.valor,
                "porcentaje_hasta": entidad.porcentaje_hasta.valor,
                "codigo": entidad.codigo.valor,
            }
        if catalogo == "cat_tarifa_ice":
            return {
                "codigo": entidad.codigo.valor,
                "descripcion": entidad.descripcion.valor,
                "tarifa_advalorem": entidad.tarifa_advalorem,
                "tarifa_especifica": entidad.tarifa_especifica,
            }
        if catalogo == "cat_tarifa_iva":
            return {
                "codigo": entidad.codigo.valor,
                "porcentaje": entidad.porcentaje.valor,
                "descripcion": entidad.descripcion.valor,
            }
        if catalogo == "cat_tipo_comprobantes":
            return {
                "codigo": entidad.codigo.valor,
                "nombre": entidad.nombre.valor,
                "cod_portal_sri": entidad.cod_portal_sri,
            }
        if catalogo == "cat_tipo_emision":
            return {"codigo": entidad.codigo.valor, "descripcion": entidad.descripcion.valor}
        if catalogo == "cat_tipo_identificacion":
            return {"codigo": entidad.codigo.valor, "nombre": entidad.nombre.valor}
        raise ValueError(f"Catalogo no soportado: {catalogo}")

    @staticmethod
    def _record_to_entity(catalogo: CatalogoNombre, record: dict[str, Any]) -> CatalogoEntity:
        if catalogo == "cat_ambientes":
            return CatAmbiente(
                codigo=CodigoEnteroCatalogo(record["codigo"]),
                nombre=TextoCatalogo(record["nombre"]),
            )
        if catalogo == "cat_codigo_sustento":
            return CatCodigoSustento(
                codigo=CodigoTextoCatalogo(record["codigo"]),
                tipo=TextoCatalogo(record["tipo"]),
                cod_tipo_comprobante=record["cod_tipo_comprobante"],
            )
        if catalogo == "cat_documentos_sustento":
            return CatDocumentoSustento(
                codigo=CodigoEnteroCatalogo(record["codigo"]),
                tipo=TextoCatalogo(record["tipo"]),
                transaccion=record["transaccion"],
                sustento=record["sustento"],
            )
        if catalogo == "cat_formas_pago":
            return CatFormaPago(
                codigo=CodigoTextoCatalogo(record["codigo"]),
                nombre=TextoCatalogo(record["nombre"]),
            )
        if catalogo == "cat_impuestos":
            return CatImpuesto(
                codigo=CodigoEnteroCatalogo(record["codigo"]),
                impuesto=TextoCatalogo(record["impuesto"]),
            )
        if catalogo == "cat_impuestos_retencion":
            return CatImpuestoRetencion(
                codigo=CodigoEnteroCatalogo(record["codigo"]),
                descripcion=TextoCatalogo(record["descripcion"]),
            )
        if catalogo == "cat_retencion_isd":
            return CatRetencionIsd(
                codigo=CodigoEnteroCatalogo(record["codigo"]),
                porcentaje=PorcentajeCatalogo(record["porcentaje"]),
                descripcion=TextoCatalogo(record["descripcion"]),
            )
        if catalogo == "cat_retencion_iva":
            return CatRetencionIva(
                codigo=CodigoEnteroCatalogo(record["codigo"]),
                porcentaje=PorcentajeCatalogo(record["porcentaje"]),
                descripcion=TextoCatalogo(record["descripcion"]),
            )
        if catalogo == "cat_retencion_ivapre_renta":
            return CatRetencionIvaPreRenta(
                codigo=CodigoEnteroCatalogo(record["codigo"]),
                porcentaje=PorcentajeCatalogo(record["porcentaje"]),
                descripcion=TextoCatalogo(record["descripcion"]),
                tarifa=record["tarifa"],
            )
        if catalogo == "cat_retencion_renta":
            return CatRetencionRenta(
                id=record["id"],
                descripcion=TextoCatalogo(record["descripcion"]),
                porcentaje_desde=PorcentajeCatalogo(record["porcentaje_desde"]),
                porcentaje_hasta=PorcentajeCatalogo(record["porcentaje_hasta"]),
                codigo=CodigoTextoCatalogo(record["codigo"]),
            )
        if catalogo == "cat_tarifa_ice":
            return CatTarifaIce(
                codigo=CodigoEnteroCatalogo(record["codigo"]),
                descripcion=TextoCatalogo(record["descripcion"]),
                tarifa_advalorem=record["tarifa_advalorem"],
                tarifa_especifica=record["tarifa_especifica"],
            )
        if catalogo == "cat_tarifa_iva":
            return CatTarifaIva(
                codigo=CodigoTarifaCatalogo(record["codigo"]),
                porcentaje=PorcentajeCatalogo(record["porcentaje"]),
                descripcion=TextoCatalogo(record["descripcion"]),
            )
        if catalogo == "cat_tipo_comprobantes":
            return CatTipoComprobante(
                codigo=CodigoTextoCatalogo(record["codigo"]),
                nombre=TextoCatalogo(record["nombre"]),
                cod_portal_sri=record["cod_portal_sri"],
            )
        if catalogo == "cat_tipo_emision":
            return CatTipoEmision(
                codigo=CodigoEnteroCatalogo(record["codigo"]),
                descripcion=TextoCatalogo(record["descripcion"]),
            )
        if catalogo == "cat_tipo_identificacion":
            return CatTipoIdentificacion(
                codigo=CodigoTextoCatalogo(record["codigo"]),
                nombre=TextoCatalogo(record["nombre"]),
            )
        raise ValueError(f"Catalogo no soportado: {catalogo}")
