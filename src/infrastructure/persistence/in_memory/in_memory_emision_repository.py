from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field

from src.application.emision.ports.documento_repository import (
    DocumentoEmitidoRepository,
    NotaDeSustento,
    RetencionDeSustento,
    DocumentoFiltros,
    DocumentoReporteRow,
    DocumentoTotales,
)
from typing import Any

Factura = Any  # el repositorio no depende del tipo concreto de documento
from src.application.emision.ports.consulta_documentos_emitidos import ConsultaDocumentosEmitidos
from src.application.emision.ports.emision_repository import EmisionRepository
from src.domain.errors.domain_errors import EntityNotFoundError


@dataclass
class InMemoryDocumentoRepository(DocumentoEmitidoRepository):
    """Repositorio en memoria para cualquier comprobante con detalles e impuestos (tests y modo sin BD)."""

    ambientes: dict[int, str] = field(default_factory=lambda: {1: "PRUEBAS", 2: "PRODUCCION"})
    # empresa id -> (ruc, razon_social); usado solo por el reporte.
    empresas: dict[int, tuple[str, str]] = field(default_factory=dict)
    _data: dict[int, Factura] = field(default_factory=dict)
    _seq: int = 1
    _correo_enviado: set[int] = field(default_factory=set)
    alias_id_receptor = "id_comprador"  # nombre de la columna del id del receptor en el reporte

    def _buscar_por_clave(self, clave: str) -> Factura | None:
        return next((f for f in self._data.values() if f.clave_acceso.valor == clave), None)

    def existe_documento(
        self, id_empresa: int, estab: str, pto_emi: str | None = None, ambiente: int | None = None
    ) -> bool:
        return any(
            d.empresa == id_empresa
            and d.estab.valor == estab
            and (pto_emi is None or d.pto_emi.valor == pto_emi)
            and (ambiente is None or d.ambiente.valor == ambiente)
            for d in self._data.values()
        )

    def notas_de_credito_de(self, empresa: int, numero_factura: str) -> list[NotaDeSustento]:
        return self._notas_de(empresa, numero_factura, "04", lambda d: d.valor_modificacion())

    def notas_de_debito_de(self, empresa: int, numero_factura: str) -> list[NotaDeSustento]:
        return self._notas_de(empresa, numero_factura, "05", lambda d: d.valor_total())

    def _notas_de(self, empresa: int, numero_factura: str, cod_doc: str, total) -> list[NotaDeSustento]:
        buscado = numero_factura.replace("-", "")
        return [
            NotaDeSustento(
                clave_acceso=d.clave_acceso.valor, estado_sri=d.estado_sri.valor, total=total(d),
                fecha_emision=d.fecha_emision, numero=f"{d.estab.valor}-{d.pto_emi.valor}-{d.secuencial.valor}",
            )
            for d in self._data.values()
            if d.empresa == empresa and getattr(d.cod_doc, "valor", None) == cod_doc
            and d.cod_doc_modificado.valor == "01" and d.num_doc_modificado.valor.replace("-", "") == buscado
        ]

    def upsert(self, factura: Factura) -> tuple[Factura, bool]:
        existente = self._buscar_por_clave(factura.clave_acceso.valor)
        nueva = deepcopy(factura)
        if existente is None:
            nueva.id = self._seq
            self._seq += 1
            creada = True
        else:
            nueva.id = existente.id
            # Igual que en Postgres: se conservan mensaje, fecha de autorizacion y XML previos.
            nueva.mensaje_sri = existente.mensaje_sri
            nueva.fecha_autorizacion = existente.fecha_autorizacion
            nueva.xml_enviado = existente.xml_enviado
            nueva.xml_autorizado = existente.xml_autorizado
            creada = False
        self._data[nueva.id] = nueva
        return deepcopy(nueva), creada

    def obtener(
        self,
        id: int | None = None,
        clave_acceso: str | None = None,
        empresas: tuple[int, ...] = (),
    ) -> Factura | None:
        if id is None and clave_acceso is None:
            return None
        for f in self._data.values():
            if id is not None and f.id != id:
                continue
            if clave_acceso is not None and f.clave_acceso.valor != clave_acceso:
                continue
            if empresas and f.empresa not in empresas:
                continue
            return deepcopy(f)
        return None

    def listar_por_estado(
        self,
        empresa: int,
        estados: tuple[str, ...] = (),
        estado_consolidacion: str | None = None,
        clave_acceso: str | None = None,
        correo_pendiente: bool = False,
    ) -> list[Factura]:
        return [
            deepcopy(f)
            for f in sorted(self._data.values(), key=lambda x: x.id)
            if f.empresa == empresa
            and (not estados or f.estado_sri.valor in estados)
            and (estado_consolidacion is None or f.estado_consolidacion == estado_consolidacion)
            and (clave_acceso is None or f.clave_acceso.valor == clave_acceso)
            and not (correo_pendiente and f.id in self._correo_enviado)
        ]

    def marcar_correo_enviado(self, factura: Factura) -> None:
        self._correo_enviado.add(factura.id)

    def actualizar_estado(self, factura: Factura) -> None:
        actual = self._data.get(factura.id)
        if actual is None:
            raise EntityNotFoundError("Factura", factura.id)
        actual.estado_sri = factura.estado_sri
        actual.mensaje_sri = factura.mensaje_sri
        actual.fecha_autorizacion = factura.fecha_autorizacion
        actual.estado_consolidacion = factura.estado_consolidacion
        actual.xml_enviado = factura.xml_enviado
        actual.xml_autorizado = factura.xml_autorizado

    def eliminar(self, id: int | None = None, clave_acceso: str | None = None) -> None:
        objetivo = self.obtener(id=id, clave_acceso=clave_acceso)
        if objetivo is None:
            raise EntityNotFoundError("Factura", id if id is not None else clave_acceso)
        del self._data[objetivo.id]

    # ------------------------------------------------------------------ reporte

    def _filtradas(self, filtros: DocumentoFiltros) -> list[Factura]:
        def cumple(f: Factura) -> bool:
            if filtros.empresas and f.empresa not in filtros.empresas:
                return False
            if filtros.emitido_a:
                nombre, id_receptor = self._receptor(f)
                texto = filtros.emitido_a.lower()
                if texto not in nombre.lower() and texto not in id_receptor.lower():
                    return False
            if filtros.fecha_desde and f.fecha_emision < filtros.fecha_desde:
                return False
            if filtros.fecha_hasta and f.fecha_emision > filtros.fecha_hasta:
                return False
            if filtros.estab and f.estab.valor != filtros.estab:
                return False
            if filtros.pto_emi and f.pto_emi.valor != filtros.pto_emi:
                return False
            if filtros.secuencial and f.secuencial.valor != filtros.secuencial:
                return False
            if filtros.clave_acceso and f.clave_acceso.valor != filtros.clave_acceso:
                return False
            if filtros.estados and f.estado_sri.valor not in filtros.estados:
                return False
            if filtros.ambiente and f.ambiente.valor != filtros.ambiente:
                return False
            return True

        return [f for f in self._data.values() if cumple(f)]

    @staticmethod
    def _num(f: Factura) -> str:
        return f"{f.estab.valor}-{f.pto_emi.valor}-{f.secuencial.valor}"

    # ---- columnas del reporte; los tipos con otra forma (retencion, guia...) sobreescriben estos tres metodos
    def _receptor(self, f: Factura) -> tuple[str, str]:
        return f.razon_social_comprador, f.id_comprador.valor

    def _fecha_reporte(self, f: Factura):
        return f.fecha_emision

    def _extras_fila(self, f: Factura) -> dict[str, Any]:
        impuestos = [i for d in f.detalles for i in d.impuestos]
        descuento = sum(d.descuento.valor for d in f.detalles)
        return {
            "sub_0": sum(i.base_imponible.valor for i in impuestos if i.codigo == 2 and i.codigo_porcentaje == 0),
            "sub_15": sum(i.base_imponible.valor for i in impuestos if i.codigo == 2 and i.codigo_porcentaje == 4),
            "descuento": descuento,
            "iva": sum(i.valor.valor for i in impuestos if i.codigo == 2),
            "total": sum(i.valor.valor for i in impuestos) - descuento + f.propina.valor
            + sum(d.precio_total_sin_impuestos.valor for d in f.detalles),
            **self._montos_totales(f, impuestos),
        }

    @staticmethod
    def _montos_totales(f: Factura, impuestos: list) -> dict[str, float]:
        """Subtotal sin impuestos, valor de todos los impuestos e importe total (como el XML), a dos decimales."""
        sin_impuestos = sum(d.precio_total_sin_impuestos.valor for d in f.detalles)
        valor_impuestos = sum(i.valor.valor for i in impuestos)
        propina = f.propina.valor if getattr(f, "propina", None) is not None else 0
        return {
            "total_sin_impuestos": round(sin_impuestos, 2),
            "total_impuestos": round(valor_impuestos, 2),
            "importe_total": round(sin_impuestos + valor_impuestos + propina, 2),
        }

    def _fila(self, f: Factura) -> DocumentoReporteRow:
        ruc, razon = self.empresas.get(f.empresa, ("", ""))
        nombre, id_receptor = self._receptor(f)
        base = {
            "ambiente": self.ambientes.get(f.ambiente.valor, str(f.ambiente.valor)),
            "ruc": ruc,
            "razon_social": razon,
            "fecha_emision": self._fecha_reporte(f).strftime("%d-%m-%Y"),
            "clave_acceso": f.clave_acceso.valor,
            "estado_sri": f.estado_sri.valor,
            "numero": self._num(f),
            "emitido_a": nombre,
            self.alias_id_receptor: id_receptor,
            "mensaje_sri": f.mensaje_sri,
        }
        return DocumentoReporteRow({**base, **self._extras_fila(f)})

    def reporte(self, filtros: DocumentoFiltros, page: int = 1, limit: int = 20) -> list[DocumentoReporteRow]:
        filas = sorted(
            self._filtradas(filtros), key=lambda f: (self._fecha_reporte(f), self._num(f)), reverse=True
        )
        limit = max(1, int(limit))
        inicio = (max(1, int(page)) - 1) * limit
        return [self._fila(f) for f in filas[inicio:inicio + limit]]

    def contar(self, filtros: DocumentoFiltros) -> int:
        return len(self._filtradas(filtros))

    def sumar_columnas(self, filtros: DocumentoFiltros, columnas: tuple[str, ...]) -> dict[str, float]:
        filas = [self._fila(f).valores for f in self._filtradas(filtros)]
        return {
            c: round(sum(float(v[c]) for v in filas if v.get(c) is not None), 2)
            for c in columnas
            if any(v.get(c) is not None for v in filas)
        }

    def _totales_documentos(self, docs: list[Factura]) -> dict[str, float]:
        sub0 = sub15 = desc = iva = tot = 0.0
        for f in docs:
            impuestos = [i for d in f.detalles for i in d.impuestos]
            descuento = sum(d.descuento.valor for d in f.detalles)
            sub0 += sum(i.base_imponible.valor for i in impuestos if i.codigo == 2 and i.codigo_porcentaje == 0)
            sub15 += sum(i.base_imponible.valor for i in impuestos if i.codigo == 2 and i.codigo_porcentaje == 4)
            desc += descuento
            iva += sum(i.valor.valor for i in impuestos if i.codigo == 2 and i.codigo_porcentaje == 4)
            tot += sum(i.base_imponible.valor + i.valor.valor for i in impuestos) - descuento
        return {"tot_sub_0": sub0, "tot_sub_15": sub15, "tot_descuento": desc, "tot_iva": iva, "tot": tot}

    def totales(self, filtros: DocumentoFiltros) -> DocumentoTotales:
        return DocumentoTotales(self._totales_documentos(self._filtradas(filtros)))


class InMemoryEmisionRepository(InMemoryDocumentoRepository, EmisionRepository):
    """Facturas en memoria."""


class InMemoryNotaDebitoRepository(InMemoryDocumentoRepository):
    """Notas de debito en memoria: sin detalles, los montos salen de los impuestos del documento."""

    def _extras_fila(self, n) -> dict[str, Any]:
        base = sum(i.base_imponible.valor for i in n.impuestos)
        imp = sum(i.valor.valor for i in n.impuestos)
        return {"total_sin_impuestos": base, "total_impuestos": imp, "total": base + imp}

    def _totales_documentos(self, docs: list) -> dict[str, float]:
        base = sum(i.base_imponible.valor for n in docs for i in n.impuestos)
        imp = sum(i.valor.valor for n in docs for i in n.impuestos)
        return {"tot_base": base, "tot_impuestos": imp, "tot": base + imp}


class InMemoryLiquidacionRepository(InMemoryDocumentoRepository):
    """Liquidaciones en memoria: el receptor es el proveedor."""

    alias_id_receptor = "id_proveedor"

    def _receptor(self, l) -> tuple[str, str]:
        return l.razon_social_proveedor, l.id_proveedor.valor

    def _matches_receptor(self, l, texto: str) -> bool:
        return texto in l.razon_social_proveedor.lower() or texto in l.id_proveedor.valor.lower()


class InMemoryRetencionRepository(InMemoryDocumentoRepository):
    """Retenciones en memoria: el receptor es el sujeto retenido y el monto es el total retenido."""

    alias_id_receptor = "id_sujeto_retenido"

    def _receptor(self, r) -> tuple[str, str]:
        return r.razon_social_sujeto_retenido, r.id_sujeto_retenido.valor

    def retenciones_de_sustento(self, empresa: int, numero_sustento: str, id_sujeto_retenido: str) -> list[RetencionDeSustento]:
        buscado = numero_sustento.replace("-", "")
        return [
            RetencionDeSustento(clave_acceso=r.clave_acceso.valor, estado_sri=r.estado_sri.valor)
            for r in self._data.values()
            if r.empresa == empresa and r.id_sujeto_retenido.valor == id_sujeto_retenido
            and any(d.num_doc_sustento.valor.replace("-", "") == buscado for d in r.docs_sustento)
        ]

    def _extras_fila(self, r) -> dict[str, Any]:
        return {"total_retenido": r.total_retenido()}

    def _totales_documentos(self, docs: list) -> dict[str, float]:
        return {"total_retenido": sum(r.total_retenido() for r in docs)}


class InMemoryGuiaRemisionRepository(InMemoryDocumentoRepository):
    """Guias de remision en memoria: se ordenan por fecha de inicio de transporte y no tienen montos."""

    def _receptor(self, g) -> tuple[str, str]:
        nombre = min((d.razon_social_destinatario for d in g.destinatarios), default=g.razon_social_transportista)
        return nombre, g.ruc_transportista.valor

    def _fecha_reporte(self, g):
        return g.fecha_ini_transporte

    def _fila(self, g) -> DocumentoReporteRow:
        ruc, razon = self.empresas.get(g.empresa, ("", ""))
        return DocumentoReporteRow(
            {
                "ambiente": self.ambientes.get(g.ambiente.valor, str(g.ambiente.valor)),
                "ruc": ruc,
                "razon_social": razon,
                "clave_acceso": g.clave_acceso.valor,
                "estado_sri": g.estado_sri.valor,
                "numero": self._num(g),
                "destinatario": self._receptor(g)[0],
                "ruc_transportista": g.ruc_transportista.valor,
                "mensaje_sri": g.mensaje_sri,
                "fecha_ini_transporte": g.fecha_ini_transporte.strftime("%d-%m-%Y"),
                "fecha_fin_transporte": g.fecha_fin_transporte.strftime("%d-%m-%Y"),
            }
        )

    def _totales_documentos(self, docs: list) -> dict[str, float]:
        return {}


@dataclass
class InMemoryConsultaDocumentosEmitidos(ConsultaDocumentosEmitidos):
    """Pregunta a los repositorios en memoria de los seis tipos de comprobante."""

    repositorios: tuple[InMemoryDocumentoRepository, ...] = ()

    def hay_documentos(
        self, id_empresa: int, estab: str, pto_emi: str | None = None, ambiente: int | None = None
    ) -> bool:
        return any(r.existe_documento(id_empresa, estab, pto_emi, ambiente) for r in self.repositorios)
