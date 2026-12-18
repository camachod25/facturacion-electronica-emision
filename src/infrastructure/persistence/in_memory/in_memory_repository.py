from __future__ import annotations

import re
from dataclasses import dataclass, field
from dataclasses import replace
from threading import Lock
from typing import Any, cast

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
from src.domain.empresas.entities.empresa import Empresa
from src.domain.catalogos.entities.catalogos import CatRetencionRenta
from src.domain.errors.domain_errors import (
    DomainValidationError,
    EntityNotFoundError,
)
from src.domain.establecimientos.entities.establecimiento import Establecimiento
from src.domain.puntos_emision.entities.punto_emision import SECUENCIAL_MAXIMO, TIPOS_SECUENCIAL, PuntoEmision
from src.domain.puntos_emision.value_objects.secuenciales import SecuencialPuntoEmision


def _coincide_ilike(texto: str, patron: str) -> bool:
    """Equivalente en memoria de `texto ILIKE patron` de Postgres: % y _ son comodines y \\ escapa el siguiente caracter."""
    regex: list[str] = []
    i = 0
    while i < len(patron):
        c = patron[i]
        if c == "\\" and i + 1 < len(patron):
            i += 1
            regex.append(re.escape(patron[i]))
        elif c == "%":
            regex.append(".*")
        elif c == "_":
            regex.append(".")
        else:
            regex.append(re.escape(c))
        i += 1
    return re.fullmatch("".join(regex), texto, re.IGNORECASE | re.DOTALL) is not None


@dataclass
class InMemoryCatalogosRepository(CatalogosRepository):
    _data: dict[CatalogoNombre, dict[int | str, CatalogoEntity]] = field(
        default_factory=lambda: {
            "cat_ambientes": {},
            "cat_codigo_sustento": {},
            "cat_documentos_sustento": {},
            "cat_formas_pago": {},
            "cat_impuestos": {},
            "cat_impuestos_retencion": {},
            "cat_retencion_isd": {},
            "cat_retencion_iva": {},
            "cat_retencion_ivapre_renta": {},
            "cat_retencion_renta": {},
            "cat_tarifa_ice": {},
            "cat_tarifa_iva": {},
            "cat_tipo_comprobantes": {},
            "cat_tipo_emision": {},
            "cat_tipo_identificacion": {},
        }
    )
    _retencion_renta_seq: int = 1

    def crear(self, catalogo: CatalogoNombre, entidad: CatalogoEntity) -> CatalogoEntity:
        key = self._extract_key(catalogo, entidad)
        entity_to_store = entidad

        if catalogo == "cat_retencion_renta" and key is None:
            key = self._retencion_renta_seq
            self._retencion_renta_seq += 1
            entity_to_store = replace(entidad, id=key)

        self._data[catalogo][key] = entity_to_store
        return entity_to_store

    def obtener(self, catalogo: CatalogoNombre, clave: int | str) -> CatalogoEntity | None:
        return self._data[catalogo].get(clave)

    def listar(
        self,
        catalogo: CatalogoNombre,
        filtros: dict[str, object] | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> CatalogoListResult:
        records = list(self._data[catalogo].values())
        filtros = filtros or {}

        for campo, valor in filtros.items():
            records = [r for r in records if self._matches(r, campo, valor)]

        total = len(records)
        page = max(1, int(page))
        limit = max(1, int(limit))
        total_pages = (total + limit - 1) // limit if total else 0
        start = (page - 1) * limit
        end = start + limit
        items = records[start:end]

        return CatalogoListResult(
            items=items,
            total=total,
            page=page,
            limit=limit,
            total_pages=total_pages,
        )

    def eliminar(self, catalogo: CatalogoNombre, clave: int | str) -> bool:
        if clave not in self._data[catalogo]:
            return False
        del self._data[catalogo][clave]
        return True

    @staticmethod
    def _extract_key(catalogo: CatalogoNombre, entidad: CatalogoEntity) -> int | str | None:
        if catalogo == "cat_retencion_renta":
            return cast(CatRetencionRenta, entidad).id
        return cast(Any, entidad).codigo.valor

    @staticmethod
    def _matches(entidad: CatalogoEntity, campo: str, valor: object) -> bool:
        current = getattr(entidad, campo, None)
        if hasattr(current, "valor"):
            current = current.valor
        return current == valor


@dataclass
class InMemoryEmpresasRepository(EmpresasRepository):
    _data: dict[int, Empresa] = field(default_factory=dict)
    _seq: int = 1

    def _new_id(self) -> int:
        current = self._seq
        self._seq += 1
        return current

    def _find_by_ruc(self, ruc: str | None) -> Empresa | None:
        if ruc is None:
            return None
        for item in self._data.values():
            if str(item.ruc) == ruc:
                return item
        return None

    def _match_empresa(
        self,
        empresa: Empresa,
        *,
        ruc: str | None,
        razon_social: str | None,
        direccion_matriz: str | None,
        correo: str | None,
        telefono: str | None,
        nombre_comercial: str | None,
        contribuyente_especial: str | None,
        obligado_contabilidad: str | None,
        contribuyente_rimpe: str | None,
        agente_retencion: int | None,
        gran_contribuyente: str | None,
    ) -> bool:
        if ruc is not None and str(empresa.ruc) != ruc:
            return False
        if razon_social is not None and str(empresa.razon_social) != razon_social:
            return False
        if direccion_matriz is not None and str(empresa.direccion_matriz) != direccion_matriz:
            return False
        if correo is not None and (empresa.correo is None or str(empresa.correo) != correo):
            return False
        if telefono is not None and (empresa.telefono is None or str(empresa.telefono) != telefono):
            return False
        if nombre_comercial is not None and (
            empresa.nombre_comercial is None or str(empresa.nombre_comercial) != nombre_comercial
        ):
            return False
        if contribuyente_especial is not None and (
            empresa.contribuyente_especial is None
            or str(empresa.contribuyente_especial) != contribuyente_especial
        ):
            return False
        if obligado_contabilidad is not None and (
            empresa.obligado_contabilidad is None
            or str(empresa.obligado_contabilidad) != obligado_contabilidad
        ):
            return False
        if contribuyente_rimpe is not None and (
            empresa.contribuyente_rimpe is None
            or str(empresa.contribuyente_rimpe) != contribuyente_rimpe
        ):
            return False
        if agente_retencion is not None and (
            empresa.agente_retencion is None or empresa.agente_retencion.valor != agente_retencion
        ):
            return False
        if gran_contribuyente is not None and (
            empresa.gran_contribuyente is None or str(empresa.gran_contribuyente) != gran_contribuyente
        ):
            return False
        return True

    def upsert(self, empresa: Empresa) -> tuple[Empresa, bool]:
        # Como en PG: la clave cifrada de la firma solo la escribe guardar_clave_firma.
        if empresa.id is not None and empresa.id in self._data:
            empresa = replace(empresa, firma_clave_cifrada=self._data[empresa.id].firma_clave_cifrada)
            self._data[empresa.id] = empresa
            return empresa, False

        existing = self._find_by_ruc(str(empresa.ruc))
        if existing is not None:
            empresa = replace(empresa, id=existing.id, firma_clave_cifrada=existing.firma_clave_cifrada)
            self._data[empresa.id] = empresa
            return empresa, False

        empresa = replace(empresa, firma_clave_cifrada=None)
        if empresa.id is None:
            empresa = replace(empresa, id=self._new_id())
            self._data[empresa.id] = empresa
            return empresa, True

        if empresa.id >= self._seq:
            self._seq = empresa.id + 1
        self._data[empresa.id] = empresa
        return empresa, True

    def obtener(self, id: int | None = None, ruc: str | None = None) -> Empresa | None:
        if id is not None:
            return self._data.get(id)
        return self._find_by_ruc(ruc)

    def reemplazar_clave_firma(self, id: int, actual: str, nueva: str) -> bool:
        empresa = self._data.get(id)
        if empresa is None or empresa.firma_clave_cifrada != actual:
            return False
        self._data[id] = replace(empresa, firma_clave_cifrada=nueva)
        return True

    def guardar_clave_firma(self, id: int, clave_cifrada: str | None) -> None:
        actual = self._data.get(id)
        if actual is None:
            raise EntityNotFoundError("Empresa", id)
        self._data[id] = replace(actual, firma_clave_cifrada=clave_cifrada)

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
        rows = [
            item
            for item in self._data.values()
            if self._match_empresa(
                item,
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
        ]
        rows.sort(key=lambda x: x.id or 0, reverse=True)
        page_number = max(1, int(page))
        limit_number = max(1, int(limit))
        start = (page_number - 1) * limit_number
        end = start + limit_number
        return rows[start:end]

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
        return len(
            [
                item
                for item in self._data.values()
                if self._match_empresa(
                    item,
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
            ]
        )

    def eliminar(self, id: int | None = None, ruc: str | None = None) -> None:
        if id is not None:
            if id not in self._data:
                raise EntityNotFoundError("Empresa", id)
            del self._data[id]
            return

        item = self._find_by_ruc(ruc)
        if item is None:
            raise EntityNotFoundError("Empresa", ruc)
        del self._data[item.id]


@dataclass
class InMemoryEstablecimientosRepository(EstablecimientosRepository):
    _data: dict[int, Establecimiento] = field(default_factory=dict)
    _seq: int = 1

    def _new_id(self) -> int:
        current = self._seq
        self._seq += 1
        return current

    def _find_by_natural_key(
        self,
        id_empresa: int | None,
        establecimiento: str | None,
    ) -> Establecimiento | None:
        if id_empresa is None or establecimiento is None:
            return None
        for item in self._data.values():
            if item.id_empresa == id_empresa and str(item.establecimiento) == establecimiento:
                return item
        return None

    def _match_establecimiento(
        self,
        item: Establecimiento,
        *,
        id_empresa: int | None,
        establecimiento: str | None,
        alias: str | None,
        direccion: str | None,
    ) -> bool:
        if id_empresa is not None and item.id_empresa != id_empresa:
            return False
        if establecimiento is not None and str(item.establecimiento) != establecimiento:
            return False
        if alias is not None and str(item.alias) != alias:
            return False
        if direccion is not None and str(item.direccion) != direccion:
            return False
        return True

    def upsert(self, establecimiento: Establecimiento) -> tuple[Establecimiento, bool]:
        if establecimiento.id is not None and establecimiento.id in self._data:
            ocupante = self._find_by_natural_key(
                establecimiento.id_empresa, str(establecimiento.establecimiento)
            )
            if ocupante is not None and ocupante.id != establecimiento.id:
                raise DomainValidationError("Ya existe un establecimiento con ese código en la empresa.")
            self._data[establecimiento.id] = establecimiento
            return establecimiento, False

        existing = self._find_by_natural_key(
            establecimiento.id_empresa,
            str(establecimiento.establecimiento),
        )
        if existing is not None:
            establecimiento = replace(establecimiento, id=existing.id)
            self._data[establecimiento.id] = establecimiento
            return establecimiento, False

        if establecimiento.id is None:
            establecimiento = replace(establecimiento, id=self._new_id())
            self._data[establecimiento.id] = establecimiento
            return establecimiento, True

        if establecimiento.id >= self._seq:
            self._seq = establecimiento.id + 1
        self._data[establecimiento.id] = establecimiento
        return establecimiento, True

    def obtener(
        self,
        id: int | None = None,
        id_empresa: int | None = None,
        establecimiento: str | None = None,
    ) -> Establecimiento | None:
        if id is not None:
            return self._data.get(id)
        return self._find_by_natural_key(id_empresa, establecimiento)

    def listar(
        self,
        page: int = 1,
        limit: int = 20,
        id_empresa: int | None = None,
        establecimiento: str | None = None,
        alias: str | None = None,
        direccion: str | None = None,
    ) -> list[Establecimiento]:
        rows = [
            item
            for item in self._data.values()
            if self._match_establecimiento(
                item,
                id_empresa=id_empresa,
                establecimiento=establecimiento,
                alias=alias,
                direccion=direccion,
            )
        ]
        rows.sort(key=lambda x: x.id or 0, reverse=True)
        page_number = max(1, int(page))
        limit_number = max(1, int(limit))
        start = (page_number - 1) * limit_number
        end = start + limit_number
        return rows[start:end]

    def contar(
        self,
        id_empresa: int | None = None,
        establecimiento: str | None = None,
        alias: str | None = None,
        direccion: str | None = None,
    ) -> int:
        return len(
            [
                item
                for item in self._data.values()
                if self._match_establecimiento(
                    item,
                    id_empresa=id_empresa,
                    establecimiento=establecimiento,
                    alias=alias,
                    direccion=direccion,
                )
            ]
        )

    def eliminar(
        self,
        id: int | None = None,
        id_empresa: int | None = None,
        establecimiento: str | None = None,
    ) -> None:
        if id is not None:
            if id not in self._data:
                raise EntityNotFoundError("Establecimiento", id)
            del self._data[id]
            return

        item = self._find_by_natural_key(id_empresa, establecimiento)
        if item is None:
            raise EntityNotFoundError("Establecimiento", (id_empresa, establecimiento))
        del self._data[item.id]


@dataclass
class InMemoryPuntosEmisionRepository(PuntosEmisionRepository):
    _data: dict[int, PuntoEmision] = field(default_factory=dict)
    _seq: int = 1
    _lock: Lock = field(default_factory=Lock, repr=False, compare=False)

    def reservar_secuencial(self, id: int, tipo: str) -> int:
        if not isinstance(tipo, str) or tipo not in TIPOS_SECUENCIAL:
            raise DomainValidationError("El tipo de secuencial no existe.")
        with self._lock:
            punto = self._data.get(id)
            if punto is None:
                raise EntityNotFoundError("PuntoEmision", id)
            siguiente = getattr(punto, tipo).valor + 1
            if siguiente > SECUENCIAL_MAXIMO:
                raise DomainValidationError("Se agotó la numeración de este punto de emisión.")
            self._data[id] = replace(punto, **{tipo: SecuencialPuntoEmision(siguiente)})
            return siguiente

    def _new_id(self) -> int:
        current = self._seq
        self._seq += 1
        return current

    def _find_by_natural_key(
        self,
        id_establecimiento: int | None,
        punto_emision: str | None,
        ambiente: int | None = None,
    ) -> PuntoEmision | None:
        if id_establecimiento is None or punto_emision is None:
            return None
        for item in self._data.values():
            if (
                item.id_establecimiento == id_establecimiento
                and str(item.punto_emision) == punto_emision
                and (ambiente is None or item.ambiente.valor == ambiente)
            ):
                return item
        return None

    def _match_punto_emision(
        self,
        item: PuntoEmision,
        *,
        id_establecimiento: int | None,
        punto_emision: str | None,
        activo: bool | None,
        ambiente: int | None,
        info_adicional: str | None,
    ) -> bool:
        if id_establecimiento is not None and item.id_establecimiento != id_establecimiento:
            return False
        if punto_emision is not None and str(item.punto_emision) != punto_emision:
            return False
        if activo is not None and item.activo != activo:
            return False
        if ambiente is not None and item.ambiente.valor != ambiente:
            return False
        if info_adicional is not None and (
            item.info_adicional is None or str(item.info_adicional) != info_adicional
        ):
            return False
        return True

    def upsert(self, punto_emision: PuntoEmision) -> tuple[PuntoEmision, bool]:
        existing = self._find_by_natural_key(
            punto_emision.id_establecimiento,
            str(punto_emision.punto_emision),
            punto_emision.ambiente.valor,
        )
        if existing is not None and punto_emision.id is not None and existing.id != punto_emision.id:
            raise DomainValidationError(
                "Ya existe un punto de emisión con ese código en el establecimiento y ambiente."
            )

        if punto_emision.id is not None and punto_emision.id in self._data:
            self._data[punto_emision.id] = punto_emision
            return punto_emision, False

        if existing is not None:
            punto_emision = replace(punto_emision, id=existing.id)
            self._data[punto_emision.id] = punto_emision
            return punto_emision, False

        if punto_emision.id is None:
            punto_emision = replace(punto_emision, id=self._new_id())
            self._data[punto_emision.id] = punto_emision
            return punto_emision, True

        if punto_emision.id >= self._seq:
            self._seq = punto_emision.id + 1
        self._data[punto_emision.id] = punto_emision
        return punto_emision, True

    def obtener(
        self,
        id: int | None = None,
        id_establecimiento: int | None = None,
        punto_emision: str | None = None,
        ambiente: int | None = None,
    ) -> PuntoEmision | None:
        if id is not None:
            return self._data.get(id)
        return self._find_by_natural_key(id_establecimiento, punto_emision, ambiente)

    def listar(
        self,
        page: int = 1,
        limit: int = 20,
        id_establecimiento: int | None = None,
        punto_emision: str | None = None,
        activo: bool | None = None,
        ambiente: int | None = None,
        info_adicional: str | None = None,
    ) -> list[PuntoEmision]:
        rows = [
            item
            for item in self._data.values()
            if self._match_punto_emision(
                item,
                id_establecimiento=id_establecimiento,
                punto_emision=punto_emision,
                activo=activo,
                ambiente=ambiente,
                info_adicional=info_adicional,
            )
        ]
        rows.sort(key=lambda x: x.id or 0, reverse=True)
        page_number = max(1, int(page))
        limit_number = max(1, int(limit))
        start = (page_number - 1) * limit_number
        end = start + limit_number
        return rows[start:end]

    def contar(
        self,
        id_establecimiento: int | None = None,
        punto_emision: str | None = None,
        activo: bool | None = None,
        ambiente: int | None = None,
        info_adicional: str | None = None,
    ) -> int:
        return len(
            [
                item
                for item in self._data.values()
                if self._match_punto_emision(
                    item,
                    id_establecimiento=id_establecimiento,
                    punto_emision=punto_emision,
                    activo=activo,
                    ambiente=ambiente,
                    info_adicional=info_adicional,
                )
            ]
        )

    def eliminar(
        self,
        id: int | None = None,
        id_establecimiento: int | None = None,
        punto_emision: str | None = None,
    ) -> None:
        if id is not None:
            if id not in self._data:
                raise EntityNotFoundError("PuntoEmision", id)
            del self._data[id]
            return

        item = self._find_by_natural_key(id_establecimiento, punto_emision)
        if item is None:
            raise EntityNotFoundError("PuntoEmision", (id_establecimiento, punto_emision))
        del self._data[item.id]


