from __future__ import annotations

from typing import Any

from src.application.emision.ports.documento_repository import RetencionDeSustento

from src.domain.emision.entities.componentes import (
    DocumentoSustentoRetencion,
    ImpuestoDetalle,
    ImpuestoReembolso,
    InfoAdicional,
    PagoDocumento,
    ReembolsoLiquidacion,
    RetencionDocumentoSustento,
)
from src.domain.emision.entities.retencion import Retencion
from src.domain.emision.value_objects.contacto import CorreoElectronico, EstadoSri
from src.domain.emision.value_objects.identificadores import (
    Ambiente,
    ClaveAcceso,
    CodigoCatalogo,
    CodigoDocumento,
    CodigoRetencion,
    Establecimiento,
    IdentificacionTributaria,
    NumeroAutorizacion,
    NumeroDocumentoSustento,
    PuntoEmision,
    Secuencial,
    TipoEmision,
    TipoIdentificacion,
)
from src.domain.emision.value_objects.montos import MontoNoNegativo, PorcentajeRetencion, TarifaNoNegativa
from src.domain.emision.value_objects.periodo_fiscal import PeriodoFiscalRetencion
from src.infrastructure.persistence.db.pg_documento_base import PgDocumentoRepositoryBase, TablasDocumento

_CABECERA = (
    "id, ambiente, tipo_emision, empresa, cod_doc, estab, pto_emi, secuencial, clave_acceso, fecha_emision, "
    "tipo_id_sujeto_retenido, tipo_sujeto_retenido, tipo_rel, razon_social_sujeto_retenido, id_sujeto_retenido, "
    "direccion_sujeto_retenido, telefono_sujeto_retenido, correo_sujeto_retenido, periodo_fiscal, pk_cliente, "
    "estado_sri, mensaje_sri, fecha_autorizacion, estado_consolidacion, xml_enviado, xml_autorizado"
)

_SUB_RETENIDO = (
    "SELECT COALESCE(SUM(r.valor_retenido), 0) FROM docs_sustento_retenciones d "
    "JOIN retenciones_doc_sustento r ON r.id_doc_sustento = d.id WHERE d.id_retencion = c.id"
)

_DOCS_DE = "(SELECT id FROM docs_sustento_retenciones WHERE id_retencion = %s)"


def _codigo(valor: str | None):
    return CodigoCatalogo(valor) if valor else None


class PgRetencionRepository(PgDocumentoRepositoryBase):
    """Comprobantes de retencion (cab_retenciones, documentos sustento y sus tablas hijas)."""

    tablas = TablasDocumento(
        cab="cab_retenciones",
        columnas_cabecera=_CABECERA,
        hijos=(("info_adicional_retenciones", "id_retencion"),),
        receptor_nombre="razon_social_sujeto_retenido",
        receptor_id="id_sujeto_retenido",
        receptor_id_alias="id_sujeto_retenido",
    )

    def _borrar_hijos(self, cur, id_doc: int) -> None:
        cur.execute(
            "DELETE FROM impuestos_reembolsos_doc_sustento WHERE id_reembolso_doc_sus IN "
            f"(SELECT id FROM reembolsos_doc_sustento WHERE id_doc_sustento IN {_DOCS_DE})", (id_doc,),
        )
        for tabla in ("reembolsos_doc_sustento", "impuestos_doc_sustento", "retenciones_doc_sustento", "pagos_doc_sustento"):
            cur.execute(f"DELETE FROM {tabla} WHERE id_doc_sustento IN {_DOCS_DE}", (id_doc,))
        cur.execute("DELETE FROM docs_sustento_retenciones WHERE id_retencion = %s", (id_doc,))
        super()._borrar_hijos(cur, id_doc)

    def retenciones_de_sustento(self, empresa: int, numero_sustento: str, id_sujeto_retenido: str) -> list[RetencionDeSustento]:
        sql = (
            "SELECT DISTINCT c.clave_acceso, c.estado_sri FROM cab_retenciones c "
            "JOIN docs_sustento_retenciones d ON d.id_retencion = c.id "
            "WHERE c.empresa = %s AND c.id_sujeto_retenido = %s "
            "AND replace(d.num_doc_sustento, '-', '') = replace(%s, '-', '')"
        )
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (empresa, id_sujeto_retenido, numero_sustento))
                return [RetencionDeSustento(clave, estado) for clave, estado in cur.fetchall()]

    def _valores_cabecera(self, r: Retencion) -> dict[str, Any]:
        return {
            "ambiente": r.ambiente.valor, "tipo_emision": r.tipo_emision.valor, "empresa": r.empresa,
            "cod_doc": r.cod_doc.valor, "estab": r.estab.valor, "pto_emi": r.pto_emi.valor,
            "secuencial": r.secuencial.valor, "clave_acceso": r.clave_acceso.valor,
            "fecha_emision": r.fecha_emision, "tipo_id_sujeto_retenido": r.tipo_id_sujeto_retenido.valor,
            "tipo_sujeto_retenido": r.tipo_sujeto_retenido, "tipo_rel": r.tipo_rel or "SI",
            "razon_social_sujeto_retenido": r.razon_social_sujeto_retenido.strip(),
            "id_sujeto_retenido": r.id_sujeto_retenido.valor,
            "direccion_sujeto_retenido": r.direccion_sujeto_retenido,
            "telefono_sujeto_retenido": r.telefono_sujeto_retenido,
            "correo_sujeto_retenido": r.correo_sujeto_retenido.valor if r.correo_sujeto_retenido else None, "periodo_fiscal": r.periodo_fiscal.valor,
            "pk_cliente": r.pk_cliente, "estado_sri": r.estado_sri.valor, "mensaje_sri": r.mensaje_sri,
            "fecha_autorizacion": r.fecha_autorizacion, "estado_consolidacion": r.estado_consolidacion,
            "xml_enviado": r.xml_enviado, "xml_autorizado": r.xml_autorizado,
        }

    def _insertar_hijos(self, cur, id_ret: int, r: Retencion) -> None:
        for d in r.docs_sustento:
            cur.execute(
                """INSERT INTO docs_sustento_retenciones (id_retencion, cod_sustento, num_doc_sustento,
                       fecha_emision_doc_sustento, fecha_registro_fiscal, num_aut_doc_sustento, pago_ext_loc, tipo_regi,
                       pago_efec_pago, aplic_conv_dob_trib, pag_ext_suj_ret_nor_leg, pago_reg_fis, cod_doc_sustento)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
                (id_ret, d.cod_sustento.valor, d.num_doc_sustento.valor, d.fecha_emision_doc_sustento,
                 d.fecha_registro_fiscal, d.num_aut_doc_sustento.valor, d.pago_ext_loc.valor,
                 _v(d.tipo_regi), _v(d.pago_efec_pago), _v(d.aplic_conv_dob_trib), _v(d.pag_ext_suj_ret_nor_leg),
                 _v(d.pago_reg_fis), d.cod_doc_sustento.valor),
            )
            id_doc = cur.fetchone()[0]
            for i in d.impuestos:
                cur.execute(
                    """INSERT INTO impuestos_doc_sustento (id_doc_sustento, codigo, codigo_porcentaje, base_imponible, tarifa, valor)
                       VALUES (%s,%s,%s,%s,%s,%s)""",
                    (id_doc, i.codigo, i.codigo_porcentaje, i.base_imponible.valor, i.tarifa.valor, i.valor.valor),
                )
            for x in d.retenciones:
                cur.execute(
                    """INSERT INTO retenciones_doc_sustento (id_doc_sustento, codigo, codigo_retencion, base_imponible,
                           porcentaje_retener, valor_retenido, fecha_pago_div, im_renta_soc, ejer_fis_ut_div,
                           num_caj_ban, prec_caj_ban)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (id_doc, x.codigo, x.codigo_retencion.valor, x.base_imponible.valor, x.porcentaje_retener.valor,
                     x.valor_retenido.valor, x.fecha_pago_div, _m(x.im_renta_soc), x.ejer_fis_ut_div, x.num_caj_ban,
                     _m(x.prec_caj_ban)),
                )
            for p in d.pagos:
                cur.execute(
                    "INSERT INTO pagos_doc_sustento (id_doc_sustento, forma_pago, total, plazo, unidad_tiempo) VALUES (%s,%s,%s,%s,%s)",
                    (id_doc, p.forma_pago.valor, p.total.valor, p.plazo, p.unidad_tiempo),
                )
            for re in d.reembolsos:
                cur.execute(
                    """INSERT INTO reembolsos_doc_sustento (id_doc_sustento, tipo_id_proveedor, id_proveedor,
                           cod_pais_pago_proveedor, tipo_proveedor, cod_doc_reembolso, estab_doc_reembolso,
                           pto_emi_reembolso, secuencial_reembolso, fecha_emision_reembolso, num_autorizacion_reembolso)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
                    (id_doc, re.tipo_id_proveedor, re.id_proveedor, re.cod_pais_pago_proveedor, re.tipo_proveedor,
                     re.cod_doc_reembolso, re.estab_doc_reembolso, re.pto_emi_reembolso, re.secuencial_reembolso,
                     re.fecha_emision_reembolso, re.num_autorizacion_reembolso),
                )
                id_re = cur.fetchone()[0]
                for i in re.impuestos:
                    cur.execute(
                        """INSERT INTO impuestos_reembolsos_doc_sustento
                               (id_reembolso_doc_sus, codigo, codigo_porcentaje, tarifa, base_imponible, impuesto)
                           VALUES (%s,%s,%s,%s,%s,%s)""",
                        (id_re, i.codigo, i.codigo_porcentaje, i.tarifa.valor, i.base_imponible.valor, i.impuesto.valor),
                    )
        for ia in r.info_adicional:
            cur.execute(
                "INSERT INTO info_adicional_retenciones (id_retencion, nombre, valor) VALUES (%s,%s,%s)",
                (id_ret, ia.nombre, ia.valor),
            )

    def _cargar_hijos(self, cur, ids: list[int]) -> dict:
        docs = self.filas(cur, "SELECT * FROM docs_sustento_retenciones WHERE id_retencion = ANY(%s) ORDER BY id", ids)
        ids_doc = [d["id"] for d in docs]
        vacio: list[dict] = []
        por_doc = lambda t: self.filas(cur, f"SELECT * FROM {t} WHERE id_doc_sustento = ANY(%s) ORDER BY id", ids_doc) if ids_doc else vacio
        reembolsos = por_doc("reembolsos_doc_sustento")
        imp_reembolsos = (
            self.filas(
                cur, "SELECT * FROM impuestos_reembolsos_doc_sustento WHERE id_reembolso_doc_sus = ANY(%s) ORDER BY id",
                [r["id"] for r in reembolsos],
            )
            if reembolsos
            else vacio
        )
        return {
            "docs": docs,
            "impuestos": por_doc("impuestos_doc_sustento"),
            "retenciones": por_doc("retenciones_doc_sustento"),
            "pagos": por_doc("pagos_doc_sustento"),
            "reembolsos": reembolsos,
            "impuestos_reembolso": imp_reembolsos,
            "info": self.filas(cur, "SELECT * FROM info_adicional_retenciones WHERE id_retencion = ANY(%s) ORDER BY id", ids),
        }

    def _to_entity(self, c: dict, h: dict) -> Retencion:
        docs = []
        for d in (x for x in h["docs"] if x["id_retencion"] == c["id"]):
            docs.append(
                DocumentoSustentoRetencion(
                    cod_sustento=CodigoCatalogo(d["cod_sustento"]),
                    num_doc_sustento=NumeroDocumentoSustento(d["num_doc_sustento"]),
                    fecha_emision_doc_sustento=d["fecha_emision_doc_sustento"],
                    fecha_registro_fiscal=d["fecha_registro_fiscal"],
                    num_aut_doc_sustento=NumeroAutorizacion(d["num_aut_doc_sustento"]),
                    pago_ext_loc=CodigoCatalogo(d["pago_ext_loc"]),
                    tipo_regi=_codigo(d["tipo_regi"]),
                    pago_efec_pago=_codigo(d["pago_efec_pago"]),
                    aplic_conv_dob_trib=_codigo(d["aplic_conv_dob_trib"]),
                    pag_ext_suj_ret_nor_leg=_codigo(d["pag_ext_suj_ret_nor_leg"]),
                    pago_reg_fis=_codigo(d["pago_reg_fis"]),
                    cod_doc_sustento=CodigoCatalogo(d["cod_doc_sustento"]),
                    retenciones=[
                        RetencionDocumentoSustento(
                            codigo=int(x["codigo"]), codigo_retencion=CodigoRetencion(x["codigo_retencion"]),
                            base_imponible=MontoNoNegativo(x["base_imponible"]),
                            porcentaje_retener=PorcentajeRetencion(x["porcentaje_retener"]),
                            valor_retenido=MontoNoNegativo(x["valor_retenido"]), fecha_pago_div=x["fecha_pago_div"],
                            im_renta_soc=_monto(x["im_renta_soc"]), ejer_fis_ut_div=x["ejer_fis_ut_div"],
                            num_caj_ban=x["num_caj_ban"], prec_caj_ban=_monto(x["prec_caj_ban"]),
                        )
                        for x in h["retenciones"] if x["id_doc_sustento"] == d["id"]
                    ],
                    impuestos=[
                        ImpuestoDetalle(
                            codigo=int(i["codigo"]), codigo_porcentaje=int(i["codigo_porcentaje"]),
                            tarifa=TarifaNoNegativa(i["tarifa"]), base_imponible=MontoNoNegativo(i["base_imponible"]),
                            valor=MontoNoNegativo(i["valor"]),
                        )
                        for i in h["impuestos"] if i["id_doc_sustento"] == d["id"]
                    ],
                    pagos=[
                        PagoDocumento(
                            forma_pago=CodigoCatalogo(p["forma_pago"]), total=MontoNoNegativo(p["total"]),
                            plazo=p["plazo"], unidad_tiempo=p["unidad_tiempo"],
                        )
                        for p in h["pagos"] if p["id_doc_sustento"] == d["id"]
                    ],
                    reembolsos=[
                        ReembolsoLiquidacion(
                            tipo_id_proveedor=r["tipo_id_proveedor"], id_proveedor=r["id_proveedor"],
                            cod_pais_pago_proveedor=r["cod_pais_pago_proveedor"], tipo_proveedor=r["tipo_proveedor"],
                            cod_doc_reembolso=r["cod_doc_reembolso"], estab_doc_reembolso=r["estab_doc_reembolso"],
                            pto_emi_reembolso=r["pto_emi_reembolso"], secuencial_reembolso=r["secuencial_reembolso"],
                            fecha_emision_reembolso=r["fecha_emision_reembolso"],
                            num_autorizacion_reembolso=r["num_autorizacion_reembolso"],
                            impuestos=[
                                ImpuestoReembolso(
                                    codigo=int(i["codigo"]), codigo_porcentaje=int(i["codigo_porcentaje"]),
                                    tarifa=TarifaNoNegativa(i["tarifa"]), base_imponible=MontoNoNegativo(i["base_imponible"]),
                                    impuesto=MontoNoNegativo(i["impuesto"]),
                                )
                                for i in h["impuestos_reembolso"] if i["id_reembolso_doc_sus"] == r["id"]
                            ],
                        )
                        for r in h["reembolsos"] if r["id_doc_sustento"] == d["id"]
                    ],
                )
            )
        return Retencion(
            id=c["id"],
            ambiente=Ambiente(int(c["ambiente"])),
            tipo_emision=TipoEmision(int(c["tipo_emision"])),
            empresa=int(c["empresa"]),
            cod_doc=CodigoDocumento(c["cod_doc"]),
            estab=Establecimiento(c["estab"]),
            pto_emi=PuntoEmision(c["pto_emi"]),
            secuencial=Secuencial(c["secuencial"]),
            clave_acceso=ClaveAcceso(c["clave_acceso"]),
            fecha_emision=c["fecha_emision"],
            tipo_id_sujeto_retenido=TipoIdentificacion(c["tipo_id_sujeto_retenido"]),
            razon_social_sujeto_retenido=c["razon_social_sujeto_retenido"],
            id_sujeto_retenido=IdentificacionTributaria(c["id_sujeto_retenido"]),
            correo_sujeto_retenido=CorreoElectronico(c["correo_sujeto_retenido"]) if c["correo_sujeto_retenido"] else None,
            periodo_fiscal=PeriodoFiscalRetencion(c["periodo_fiscal"]),
            estado_sri=EstadoSri(c["estado_sri"]),
            tipo_sujeto_retenido=c["tipo_sujeto_retenido"],
            tipo_rel=c["tipo_rel"],
            direccion_sujeto_retenido=c["direccion_sujeto_retenido"],
            telefono_sujeto_retenido=c["telefono_sujeto_retenido"],
            pk_cliente=c["pk_cliente"],
            mensaje_sri=c["mensaje_sri"],
            fecha_autorizacion=c["fecha_autorizacion"],
            estado_consolidacion=c["estado_consolidacion"],
            xml_enviado=c["xml_enviado"],
            xml_autorizado=c["xml_autorizado"],
            docs_sustento=docs,
            info_adicional=[
                InfoAdicional(nombre=i["nombre"], valor=i["valor"]) for i in h["info"] if i["id_retencion"] == c["id"]
            ],
        )

    # ---- reporte propio
    def _columnas_reporte(self) -> list[tuple[str, str]]:
        return [
            ("ambiente", "a.nombre"), ("ruc", "e.ruc"), ("razon_social", "e.razon_social"),
            ("fecha_emision", "to_char(c.fecha_emision, 'DD-MM-YYYY')"),
            ("clave_acceso", "c.clave_acceso"), ("estado_sri", "c.estado_sri"), ("numero", self._num_sql()),
            ("emitido_a", "c.razon_social_sujeto_retenido"), ("id_sujeto_retenido", "c.id_sujeto_retenido"),
            ("mensaje_sri", "c.mensaje_sri"), ("total_retenido", f"({_SUB_RETENIDO})"),
        ]

    def _columnas_totales(self) -> list[tuple[str, str]]:
        return [("total_retenido", f"({_SUB_RETENIDO})")]


def _v(valor):
    return getattr(valor, "valor", valor)


def _m(valor):
    return valor.valor if valor is not None else None


def _monto(valor):
    return MontoNoNegativo(valor) if valor is not None else None
