from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime
from typing import Any

from src.application.emision.ports.documento_repository import DocumentoFiltros, DocumentoTotales
from src.domain.emision.entities.componentes import DestinatarioGuiaRemision, DetalleDestinatarioGuia, InfoAdicional
from src.domain.emision.entities.guia_remision import GuiaRemision
from src.domain.emision.value_objects.contacto import CorreoElectronico, EstadoSri
from src.domain.emision.value_objects.identificadores import (
    Ambiente,
    ClaveAcceso,
    CodigoCatalogo,
    CodigoDocumento,
    Establecimiento,
    IdentificacionTributaria,
    NumeroAutorizacion,
    NumeroDocumentoSustento,
    PlacaVehicular,
    PuntoEmision,
    Secuencial,
    TipoEmision,
    TipoIdentificacion,
)
from src.domain.emision.value_objects.montos import CantidadPositiva
from src.infrastructure.persistence.db.pg_documento_base import PgDocumentoRepositoryBase, TablasDocumento

_CABECERA = (
    "id, ambiente, tipo_emision, empresa, cod_doc, estab, pto_emi, secuencial, clave_acceso, dir_partida, "
    "tipo_id_transportista, razon_social_transportista, ruc_transportista, direccion_transportista, "
    "telefono_transportista, correo_transportista, fecha_ini_transporte, fecha_fin_transporte, placa, pk_cliente, "
    "estado_sri, mensaje_sri, fecha_autorizacion, estado_consolidacion, xml_enviado, xml_autorizado"
)

_SUB_DESTINATARIO = (
    "SELECT MIN(d.razon_social_destinatario) FROM destinatarios_guia_remision d WHERE d.id_guia_remision = c.id"
)
_DESTINATARIOS_DE = "(SELECT id FROM destinatarios_guia_remision WHERE id_guia_remision = %s)"
_DETALLES_DE = f"(SELECT id FROM det_destinatarios_guia_rem WHERE id_destinatario IN {_DESTINATARIOS_DE})"


def _fecha_de_la_clave(clave: str) -> date | None:
    """La guia no guarda su fecha de emision: son los primeros 8 digitos (ddmmyyyy) de la clave de acceso."""
    try:
        return datetime.strptime(clave[:8], "%d%m%Y").date()
    except ValueError:
        return None


def _opt(valor, tipo):
    return tipo(valor) if valor else None


class PgGuiaRemisionRepository(PgDocumentoRepositoryBase):
    """Guias de remision (cab_guias_remision, destinatarios, sus detalles e informacion adicional)."""

    tablas = TablasDocumento(
        cab="cab_guias_remision",
        columnas_cabecera=_CABECERA,
        hijos=(("info_adicional_guias_remision", "id_guia_remision"),),
        receptor_nombre="razon_social_transportista",
        receptor_id="ruc_transportista",
        campo_fecha="fecha_ini_transporte",
    )

    def _borrar_hijos(self, cur, id_doc: int) -> None:
        cur.execute(
            f"DELETE FROM detalles_adicionales_destinatarios_guia_rem WHERE id_detalle IN {_DETALLES_DE}", (id_doc,)
        )
        cur.execute(f"DELETE FROM det_destinatarios_guia_rem WHERE id_destinatario IN {_DESTINATARIOS_DE}", (id_doc,))
        cur.execute("DELETE FROM destinatarios_guia_remision WHERE id_guia_remision = %s", (id_doc,))
        super()._borrar_hijos(cur, id_doc)

    def _valores_cabecera(self, g: GuiaRemision) -> dict[str, Any]:
        return {
            "ambiente": g.ambiente.valor, "tipo_emision": g.tipo_emision.valor, "empresa": g.empresa,
            "cod_doc": g.cod_doc.valor, "estab": g.estab.valor, "pto_emi": g.pto_emi.valor,
            "secuencial": g.secuencial.valor, "clave_acceso": g.clave_acceso.valor, "dir_partida": g.dir_partida,
            "tipo_id_transportista": g.tipo_id_transportista.valor,
            "razon_social_transportista": g.razon_social_transportista.strip(),
            "ruc_transportista": g.ruc_transportista.valor, "direccion_transportista": g.direccion_transportista,
            "telefono_transportista": g.telefono_transportista, "correo_transportista": g.correo_transportista.valor if g.correo_transportista else None,
            "fecha_ini_transporte": g.fecha_ini_transporte, "fecha_fin_transporte": g.fecha_fin_transporte,
            "placa": g.placa.valor, "pk_cliente": g.pk_cliente, "estado_sri": g.estado_sri.valor,
            "mensaje_sri": g.mensaje_sri, "fecha_autorizacion": g.fecha_autorizacion,
            "estado_consolidacion": g.estado_consolidacion, "xml_enviado": g.xml_enviado,
            "xml_autorizado": g.xml_autorizado,
        }

    def _insertar_hijos(self, cur, id_guia: int, g: GuiaRemision) -> None:
        for d in g.destinatarios:
            cur.execute(
                """INSERT INTO destinatarios_guia_remision (id_guia_remision, id_destinatario, razon_social_destinatario,
                       dir_destinatario, motivo_traslado, doc_aduanero_unico, cod_estab_destino, ruta, cod_doc_sustento,
                       num_doc_sustento, num_aut_doc_sustento, fecha_emision_doc_sustento)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
                (id_guia, d.id_destinatario.valor, d.razon_social_destinatario, d.dir_destinatario, d.motivo_traslado,
                 d.doc_aduanero_unico, d.cod_estab_destino, d.ruta,
                 d.cod_doc_sustento.valor if d.cod_doc_sustento else None,
                 d.num_doc_sustento.valor if d.num_doc_sustento else None,
                 d.num_aut_doc_sustento.valor if d.num_aut_doc_sustento else None, d.fecha_emision_doc_sustento),
            )
            id_dest = cur.fetchone()[0]
            for det in d.detalles:
                cur.execute(
                    """INSERT INTO det_destinatarios_guia_rem (id_destinatario, codigo_interno, codigo_adicional,
                           descripcion, cantidad) VALUES (%s,%s,%s,%s,%s) RETURNING id""",
                    (id_dest, det.codigo_interno, det.codigo_adicional, det.descripcion, det.cantidad.valor),
                )
                id_det = cur.fetchone()[0]
                for a in det.detalles_adicionales:
                    cur.execute(
                        "INSERT INTO detalles_adicionales_destinatarios_guia_rem (id_detalle, nombre, valor) VALUES (%s,%s,%s)",
                        (id_det, a.nombre, a.valor),
                    )
        for ia in g.info_adicional:
            cur.execute(
                "INSERT INTO info_adicional_guias_remision (id_guia_remision, nombre, valor) VALUES (%s,%s,%s)",
                (id_guia, ia.nombre, ia.valor),
            )

    def _cargar_hijos(self, cur, ids: list[int]) -> dict:
        destinatarios = self.filas(
            cur, "SELECT * FROM destinatarios_guia_remision WHERE id_guia_remision = ANY(%s) ORDER BY id", ids
        )
        detalles, adicionales = [], []
        if destinatarios:
            detalles = self.filas(
                cur, "SELECT * FROM det_destinatarios_guia_rem WHERE id_destinatario = ANY(%s) ORDER BY id",
                [d["id"] for d in destinatarios],
            )
        if detalles:
            adicionales = self.filas(
                cur,
                "SELECT * FROM detalles_adicionales_destinatarios_guia_rem WHERE id_detalle = ANY(%s) ORDER BY id",
                [d["id"] for d in detalles],
            )
        return {
            "destinatarios": destinatarios,
            "detalles": detalles,
            "adicionales": adicionales,
            "info": self.filas(
                cur, "SELECT * FROM info_adicional_guias_remision WHERE id_guia_remision = ANY(%s) ORDER BY id", ids
            ),
        }

    def _to_entity(self, c: dict, h: dict) -> GuiaRemision:
        destinatarios = [
            DestinatarioGuiaRemision(
                id_destinatario=IdentificacionTributaria(d["id_destinatario"]),
                razon_social_destinatario=d["razon_social_destinatario"],
                dir_destinatario=d["dir_destinatario"],
                motivo_traslado=d["motivo_traslado"],
                doc_aduanero_unico=d["doc_aduanero_unico"],
                cod_estab_destino=d["cod_estab_destino"],
                ruta=d["ruta"],
                cod_doc_sustento=_opt(d["cod_doc_sustento"], CodigoCatalogo),
                num_doc_sustento=_opt(d["num_doc_sustento"], NumeroDocumentoSustento),
                num_aut_doc_sustento=_opt(d["num_aut_doc_sustento"], NumeroAutorizacion),
                fecha_emision_doc_sustento=d["fecha_emision_doc_sustento"],
                detalles=[
                    DetalleDestinatarioGuia(
                        codigo_interno=det["codigo_interno"], codigo_adicional=det["codigo_adicional"],
                        descripcion=det["descripcion"], cantidad=CantidadPositiva(det["cantidad"]),
                        detalles_adicionales=[
                            InfoAdicional(nombre=a["nombre"], valor=a["valor"])
                            for a in h["adicionales"] if a["id_detalle"] == det["id"] and a["nombre"] and a["valor"]
                        ],
                    )
                    for det in h["detalles"] if det["id_destinatario"] == d["id"]
                ],
            )
            for d in h["destinatarios"] if d["id_guia_remision"] == c["id"]
        ]
        return GuiaRemision(
            id=c["id"],
            ambiente=Ambiente(int(c["ambiente"])),
            tipo_emision=TipoEmision(int(c["tipo_emision"])),
            empresa=int(c["empresa"]),
            cod_doc=CodigoDocumento(c["cod_doc"]),
            estab=Establecimiento(c["estab"]),
            pto_emi=PuntoEmision(c["pto_emi"]),
            secuencial=Secuencial(c["secuencial"]),
            clave_acceso=ClaveAcceso(c["clave_acceso"]),
            dir_partida=c["dir_partida"],
            tipo_id_transportista=TipoIdentificacion(c["tipo_id_transportista"]),
            razon_social_transportista=c["razon_social_transportista"],
            ruc_transportista=IdentificacionTributaria(c["ruc_transportista"]),
            correo_transportista=CorreoElectronico(c["correo_transportista"]) if c["correo_transportista"] else None,
            fecha_ini_transporte=c["fecha_ini_transporte"],
            fecha_fin_transporte=c["fecha_fin_transporte"],
            placa=PlacaVehicular(c["placa"]),
            estado_sri=EstadoSri(c["estado_sri"]),
            direccion_transportista=c["direccion_transportista"],
            telefono_transportista=c["telefono_transportista"],
            pk_cliente=c["pk_cliente"],
            mensaje_sri=c["mensaje_sri"],
            fecha_autorizacion=c["fecha_autorizacion"],
            estado_consolidacion=c["estado_consolidacion"],
            xml_enviado=c["xml_enviado"],
            xml_autorizado=c["xml_autorizado"],
            destinatarios=destinatarios,
            info_adicional=[
                InfoAdicional(nombre=i["nombre"], valor=i["valor"])
                for i in h["info"] if i["id_guia_remision"] == c["id"]
            ],
            fecha_emision=_fecha_de_la_clave(c["clave_acceso"]),
        )

    # ---- reporte propio: sin fecha de emision ni montos; se filtra por destinatario
    def _where(self, f: DocumentoFiltros) -> tuple[str, list]:
        where, params = super()._where(replace(f, emitido_a=None))
        if f.emitido_a:
            extra = f"({_SUB_DESTINATARIO}) ILIKE %s"
            where = f"{where} AND {extra}" if where else f"WHERE {extra}"
            params.append(f"%{f.emitido_a}%")
        return where, params

    def _columnas_reporte(self) -> list[tuple[str, str]]:
        return [
            ("ambiente", "a.nombre"), ("ruc", "e.ruc"), ("razon_social", "e.razon_social"),
            ("clave_acceso", "c.clave_acceso"), ("estado_sri", "c.estado_sri"), ("numero", self._num_sql()),
            ("destinatario", f"({_SUB_DESTINATARIO})"), ("ruc_transportista", "c.ruc_transportista"),
            ("mensaje_sri", "c.mensaje_sri"),
            ("fecha_ini_transporte", "to_char(c.fecha_ini_transporte, 'DD-MM-YYYY')"),
            ("fecha_fin_transporte", "to_char(c.fecha_fin_transporte, 'DD-MM-YYYY')"),
        ]

    def totales(self, filtros: DocumentoFiltros) -> DocumentoTotales:
        return DocumentoTotales({})  # la guia de remision no maneja montos
