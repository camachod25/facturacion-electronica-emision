from __future__ import annotations

from typing import Any

from src.domain.emision.entities.componentes import (
    DetalleDocumento,
    ImpuestoDetalle,
    ImpuestoReembolso,
    InfoAdicional,
    PagoDocumento,
    ReembolsoLiquidacion,
)
from src.domain.emision.entities.liquidacion import Liquidacion
from src.domain.emision.value_objects.contacto import CorreoElectronico, EstadoSri
from src.domain.emision.value_objects.identificadores import (
    Ambiente,
    ClaveAcceso,
    CodigoCatalogo,
    CodigoDocumento,
    Establecimiento,
    IdentificacionTributaria,
    PuntoEmision,
    Secuencial,
    TipoEmision,
    TipoIdentificacion,
)
from src.domain.emision.value_objects.montos import CantidadPositiva, MontoNoNegativo, TarifaNoNegativa
from src.infrastructure.persistence.db.pg_documento_base import PgDocumentoRepositoryBase, TablasDocumento

_CABECERA = (
    "id, ambiente, tipo_emision, empresa, cod_doc, estab, pto_emi, secuencial, clave_acceso, fecha_emision, "
    "tipo_id_proveedor, razon_social_proveedor, id_proveedor, direccion_proveedor, telefono_proveedor, "
    "correo_proveedor, cod_doc_reembolso, pk_cliente, propina, moneda, estado_sri, mensaje_sri, "
    "fecha_autorizacion, estado_consolidacion, xml_enviado, xml_autorizado, maquina_fiscal_marca, "
    "maquina_fiscal_modelo, maquina_fiscal_serie"
)


class PgLiquidacionRepository(PgDocumentoRepositoryBase):
    """Liquidaciones de compra (cab_liquidaciones y sus tablas hijas, incluidos los reembolsos)."""

    tablas = TablasDocumento(
        cab="cab_liquidaciones",
        columnas_cabecera=_CABECERA,
        hijos=(("pagos_liquidaciones", "id_liquidacion"), ("info_adicional_liquidaciones", "id_liquidacion")),
        det="det_liquidaciones",
        det_fk="id_liquidacion",
        det_precio="precio_total_sin_imp",
        det_impuestos="impuestos_detalles_liquidaciones",
        det_adicionales="detalles_adicionales_liquidaciones",
        receptor_nombre="razon_social_proveedor",
        receptor_id="id_proveedor",
        receptor_id_alias="id_proveedor",
    )

    def _borrar_hijos(self, cur, id_doc: int) -> None:
        cur.execute(
            "DELETE FROM impuestos_reembolsos_liquidaciones WHERE id_reembolso_liq IN "
            "(SELECT id FROM reembolsos_liquidaciones WHERE id_liquidacion = %s)", (id_doc,),
        )
        cur.execute("DELETE FROM reembolsos_liquidaciones WHERE id_liquidacion = %s", (id_doc,))
        cur.execute(
            "DELETE FROM impuestos_detalles_liquidaciones WHERE id_detalle IN "
            "(SELECT id FROM det_liquidaciones WHERE id_liquidacion = %s)", (id_doc,),
        )
        cur.execute(
            "DELETE FROM detalles_adicionales_liquidaciones WHERE id_detalle IN "
            "(SELECT id FROM det_liquidaciones WHERE id_liquidacion = %s)", (id_doc,),
        )
        cur.execute("DELETE FROM det_liquidaciones WHERE id_liquidacion = %s", (id_doc,))
        super()._borrar_hijos(cur, id_doc)

    def _valores_cabecera(self, l: Liquidacion) -> dict[str, Any]:
        return {
            "ambiente": l.ambiente.valor, "tipo_emision": l.tipo_emision.valor, "empresa": l.empresa,
            "cod_doc": l.cod_doc.valor, "estab": l.estab.valor, "pto_emi": l.pto_emi.valor,
            "secuencial": l.secuencial.valor, "clave_acceso": l.clave_acceso.valor,
            "fecha_emision": l.fecha_emision, "tipo_id_proveedor": l.tipo_id_proveedor.valor,
            "razon_social_proveedor": l.razon_social_proveedor.strip(), "id_proveedor": l.id_proveedor.valor,
            "direccion_proveedor": l.direccion_proveedor, "telefono_proveedor": l.telefono_proveedor,
            "correo_proveedor": l.correo_proveedor.valor if l.correo_proveedor else None, "cod_doc_reembolso": l.cod_doc_reembolso,
            "pk_cliente": l.pk_cliente, "propina": l.propina.valor, "moneda": l.moneda,
            "estado_sri": l.estado_sri.valor, "mensaje_sri": l.mensaje_sri,
            "fecha_autorizacion": l.fecha_autorizacion, "estado_consolidacion": l.estado_consolidacion,
            "xml_enviado": l.xml_enviado, "xml_autorizado": l.xml_autorizado,
            "maquina_fiscal_marca": l.maquina_fiscal_marca, "maquina_fiscal_modelo": l.maquina_fiscal_modelo,
            "maquina_fiscal_serie": l.maquina_fiscal_serie,
        }

    def _insertar_hijos(self, cur, id_liq: int, l: Liquidacion) -> None:
        for p in l.pagos:
            cur.execute(
                "INSERT INTO pagos_liquidaciones (id_liquidacion, forma_pago, total, plazo, unidad_tiempo) VALUES (%s,%s,%s,%s,%s)",
                (id_liq, p.forma_pago.valor, p.total.valor, p.plazo, p.unidad_tiempo),
            )
        for d in l.detalles:
            cur.execute(
                """INSERT INTO det_liquidaciones (id_liquidacion, codigo_principal, codigo_auxiliar, descripcion,
                       cantidad, precio_unitario, descuento, precio_total_sin_imp)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
                (id_liq, d.codigo_principal, d.codigo_auxiliar, d.descripcion, d.cantidad.valor,
                 d.precio_unitario.valor, d.descuento.valor, d.precio_total_sin_impuestos.valor),
            )
            id_detalle = cur.fetchone()[0]
            for i in d.impuestos:
                cur.execute(
                    """INSERT INTO impuestos_detalles_liquidaciones
                           (id_detalle, codigo, codigo_porcentaje, tarifa, base_imponible, valor)
                       VALUES (%s,%s,%s,%s,%s,%s)""",
                    (id_detalle, i.codigo, i.codigo_porcentaje, i.tarifa.valor, i.base_imponible.valor, i.valor.valor),
                )
            for a in d.detalles_adicionales:
                cur.execute(
                    "INSERT INTO detalles_adicionales_liquidaciones (id_detalle, nombre, valor) VALUES (%s,%s,%s)",
                    (id_detalle, a.nombre, a.valor),
                )
        for r in l.reembolsos:
            cur.execute(
                """INSERT INTO reembolsos_liquidaciones (id_liquidacion, tipo_id_proveedor, id_proveedor,
                       cod_pais_pago_proveedor, tipo_proveedor, cod_doc_reembolso, estab_doc_reembolso,
                       pto_emi_reembolso, secuencial_reembolso, fecha_emision_reembolso, num_autorizacion_reembolso)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
                (id_liq, r.tipo_id_proveedor, r.id_proveedor, r.cod_pais_pago_proveedor, r.tipo_proveedor,
                 r.cod_doc_reembolso, r.estab_doc_reembolso, r.pto_emi_reembolso, r.secuencial_reembolso,
                 r.fecha_emision_reembolso, r.num_autorizacion_reembolso),
            )
            id_reembolso = cur.fetchone()[0]
            for i in r.impuestos:
                cur.execute(
                    """INSERT INTO impuestos_reembolsos_liquidaciones
                           (id_reembolso_liq, codigo, codigo_porcentaje, tarifa, base_imponible, impuesto)
                       VALUES (%s,%s,%s,%s,%s,%s)""",
                    (id_reembolso, i.codigo, i.codigo_porcentaje, i.tarifa.valor, i.base_imponible.valor, i.impuesto.valor),
                )
        for ia in l.info_adicional:
            cur.execute(
                "INSERT INTO info_adicional_liquidaciones (id_liquidacion, nombre, valor) VALUES (%s,%s,%s)",
                (id_liq, ia.nombre, ia.valor),
            )

    def _cargar_hijos(self, cur, ids: list[int]) -> dict:
        detalles = self.filas(cur, "SELECT * FROM det_liquidaciones WHERE id_liquidacion = ANY(%s) ORDER BY id", ids)
        ids_detalle = [d["id"] for d in detalles]
        impuestos, adicionales = [], []
        if ids_detalle:
            impuestos = self.filas(
                cur, "SELECT * FROM impuestos_detalles_liquidaciones WHERE id_detalle = ANY(%s) ORDER BY id", ids_detalle
            )
            adicionales = self.filas(
                cur, "SELECT * FROM detalles_adicionales_liquidaciones WHERE id_detalle = ANY(%s) ORDER BY id", ids_detalle
            )
        reembolsos = self.filas(cur, "SELECT * FROM reembolsos_liquidaciones WHERE id_liquidacion = ANY(%s) ORDER BY id", ids)
        impuestos_reembolso = []
        if reembolsos:
            impuestos_reembolso = self.filas(
                cur,
                "SELECT * FROM impuestos_reembolsos_liquidaciones WHERE id_reembolso_liq = ANY(%s) ORDER BY id",
                [r["id"] for r in reembolsos],
            )
        return {
            "detalles": detalles, "impuestos": impuestos, "adicionales": adicionales,
            "reembolsos": reembolsos, "impuestos_reembolso": impuestos_reembolso,
            "pagos": self.filas(cur, "SELECT * FROM pagos_liquidaciones WHERE id_liquidacion = ANY(%s) ORDER BY id", ids),
            "info": self.filas(cur, "SELECT * FROM info_adicional_liquidaciones WHERE id_liquidacion = ANY(%s) ORDER BY id", ids),
        }

    def _to_entity(self, c: dict, hijos: dict) -> Liquidacion:
        id_liq = c["id"]
        detalles = [
            DetalleDocumento(
                codigo_principal=d["codigo_principal"], codigo_auxiliar=d["codigo_auxiliar"],
                descripcion=d["descripcion"], cantidad=CantidadPositiva(d["cantidad"]),
                precio_unitario=MontoNoNegativo(d["precio_unitario"]), descuento=MontoNoNegativo(d["descuento"]),
                precio_total_sin_impuestos=MontoNoNegativo(d["precio_total_sin_imp"]),
                impuestos=[
                    ImpuestoDetalle(
                        codigo=int(i["codigo"]), codigo_porcentaje=int(i["codigo_porcentaje"]),
                        tarifa=TarifaNoNegativa(i["tarifa"]), base_imponible=MontoNoNegativo(i["base_imponible"]),
                        valor=MontoNoNegativo(i["valor"]),
                    )
                    for i in hijos["impuestos"] if i["id_detalle"] == d["id"]
                ],
                detalles_adicionales=[
                    InfoAdicional(nombre=a["nombre"], valor=a["valor"])
                    for a in hijos["adicionales"] if a["id_detalle"] == d["id"] and a["nombre"] and a["valor"]
                ],
            )
            for d in hijos["detalles"] if d["id_liquidacion"] == id_liq
        ]
        reembolsos = [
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
                    for i in hijos["impuestos_reembolso"] if i["id_reembolso_liq"] == r["id"]
                ],
            )
            for r in hijos["reembolsos"] if r["id_liquidacion"] == id_liq
        ]
        return Liquidacion(
            id=id_liq,
            ambiente=Ambiente(int(c["ambiente"])),
            tipo_emision=TipoEmision(int(c["tipo_emision"])),
            empresa=int(c["empresa"]),
            cod_doc=CodigoDocumento(c["cod_doc"]),
            estab=Establecimiento(c["estab"]),
            pto_emi=PuntoEmision(c["pto_emi"]),
            secuencial=Secuencial(c["secuencial"]),
            clave_acceso=ClaveAcceso(c["clave_acceso"]),
            fecha_emision=c["fecha_emision"],
            tipo_id_proveedor=TipoIdentificacion(c["tipo_id_proveedor"]),
            razon_social_proveedor=c["razon_social_proveedor"],
            id_proveedor=IdentificacionTributaria(c["id_proveedor"]),
            correo_proveedor=CorreoElectronico(c["correo_proveedor"]) if c["correo_proveedor"] else None,
            estado_sri=EstadoSri(c["estado_sri"]),
            propina=MontoNoNegativo(c["propina"] or 0),
            direccion_proveedor=c["direccion_proveedor"],
            telefono_proveedor=c["telefono_proveedor"],
            cod_doc_reembolso=c["cod_doc_reembolso"],
            pk_cliente=c["pk_cliente"],
            moneda=c["moneda"],
            mensaje_sri=c["mensaje_sri"],
            fecha_autorizacion=c["fecha_autorizacion"],
            estado_consolidacion=c["estado_consolidacion"],
            xml_enviado=c["xml_enviado"],
            xml_autorizado=c["xml_autorizado"],
            maquina_fiscal_marca=c["maquina_fiscal_marca"],
            maquina_fiscal_modelo=c["maquina_fiscal_modelo"],
            maquina_fiscal_serie=c["maquina_fiscal_serie"],
            detalles=detalles,
            pagos=[
                PagoDocumento(
                    forma_pago=CodigoCatalogo(p["forma_pago"]), total=MontoNoNegativo(p["total"]),
                    plazo=p["plazo"], unidad_tiempo=p["unidad_tiempo"],
                )
                for p in hijos["pagos"] if p["id_liquidacion"] == id_liq
            ],
            reembolsos=reembolsos,
            info_adicional=[
                InfoAdicional(nombre=i["nombre"], valor=i["valor"]) for i in hijos["info"] if i["id_liquidacion"] == id_liq
            ],
        )
