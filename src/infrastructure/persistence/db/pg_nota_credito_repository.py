from __future__ import annotations

from decimal import Decimal
from typing import Any

from src.application.emision.ports.documento_repository import NotaDeSustento

from src.domain.emision.entities.componentes import DetalleDocumento, ImpuestoDetalle, InfoAdicional
from src.domain.emision.entities.nota_credito import NotaCredito
from src.domain.emision.value_objects.contacto import CorreoElectronico, EstadoSri
from src.domain.emision.value_objects.identificadores import (
    Ambiente,
    ClaveAcceso,
    CodigoDocumento,
    Establecimiento,
    IdentificacionTributaria,
    NumeroDocumentoSustento,
    PuntoEmision,
    Secuencial,
    TipoEmision,
    TipoIdentificacion,
)
from src.domain.emision.value_objects.montos import CantidadPositiva, MontoNoNegativo, TarifaNoNegativa
from src.infrastructure.persistence.db.pg_documento_base import PgDocumentoRepositoryBase, TablasDocumento

_CABECERA = (
    "id, ambiente, tipo_emision, empresa, cod_doc, estab, pto_emi, secuencial, clave_acceso, fecha_emision, "
    "tipo_id_comprador, razon_social_comprador, id_comprador, direccion_comprador, telefono_comprador, "
    "correo_comprador, propina, moneda, cod_doc_modificado, num_doc_modificado, estado_sri, mensaje_sri, "
    "fecha_autorizacion, estado_consolidacion, xml_enviado, xml_autorizado, pk_cliente, motivo, "
    "fecha_emision_doc_sustento"
)


class PgNotaCreditoRepository(PgDocumentoRepositoryBase):
    """Notas de credito (cab_notas_credito y sus tablas hijas)."""

    tablas = TablasDocumento(
        cab="cab_notas_credito",
        columnas_cabecera=_CABECERA,
        hijos=(("info_adicional_notas_credito", "id_nota_credito"),),
        det="det_notas_credito",
        det_fk="id_nota_credito",
        det_precio="precio_total_sin_impuestos",
        det_impuestos="impuestos_detalles_notas_credito",
        det_adicionales="detalles_adicionales_notas_credito",
    )

    def notas_de_credito_de(self, empresa: int, numero_factura: str) -> list[NotaDeSustento]:
        t = self.tablas
        m = self._montos_detalle()
        sql = (
            f"SELECT c.clave_acceso, c.estado_sri, (({m['sin_imp']}) + ({m['val_imps']})), c.fecha_emision, "
            f"{self._num_sql()} FROM {t.cab} c "
            "WHERE c.empresa = %s AND c.cod_doc_modificado = '01' "
            "AND replace(c.num_doc_modificado, '-', '') = replace(%s, '-', '') ORDER BY c.fecha_emision, c.id"
        )
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, (empresa, numero_factura))
                return [
                    NotaDeSustento(clave, estado, Decimal(str(total or 0)), fecha, numero)
                    for clave, estado, total, fecha, numero in cur.fetchall()
                ]

    def _borrar_hijos(self, cur, id_doc: int) -> None:
        cur.execute(
            "DELETE FROM impuestos_detalles_notas_credito WHERE id_detalle IN "
            "(SELECT id FROM det_notas_credito WHERE id_nota_credito = %s)", (id_doc,),
        )
        cur.execute(
            "DELETE FROM detalles_adicionales_notas_credito WHERE id_detalle IN "
            "(SELECT id FROM det_notas_credito WHERE id_nota_credito = %s)", (id_doc,),
        )
        cur.execute("DELETE FROM det_notas_credito WHERE id_nota_credito = %s", (id_doc,))
        super()._borrar_hijos(cur, id_doc)

    def _valores_cabecera(self, n: NotaCredito) -> dict[str, Any]:
        return {
            "ambiente": n.ambiente.valor, "tipo_emision": n.tipo_emision.valor, "empresa": n.empresa,
            "cod_doc": n.cod_doc.valor, "estab": n.estab.valor, "pto_emi": n.pto_emi.valor,
            "secuencial": n.secuencial.valor, "clave_acceso": n.clave_acceso.valor,
            "fecha_emision": n.fecha_emision, "tipo_id_comprador": n.tipo_id_comprador.valor,
            "razon_social_comprador": n.razon_social_comprador.strip(), "id_comprador": n.id_comprador.valor,
            "direccion_comprador": n.direccion_comprador, "telefono_comprador": n.telefono_comprador,
            "correo_comprador": n.correo_comprador.valor if n.correo_comprador else None, "propina": n.propina.valor, "moneda": n.moneda,
            "cod_doc_modificado": n.cod_doc_modificado.valor, "num_doc_modificado": n.num_doc_modificado.valor,
            "estado_sri": n.estado_sri.valor, "mensaje_sri": n.mensaje_sri,
            "fecha_autorizacion": n.fecha_autorizacion, "estado_consolidacion": n.estado_consolidacion,
            "xml_enviado": n.xml_enviado, "xml_autorizado": n.xml_autorizado, "pk_cliente": n.pk_cliente,
            "motivo": n.motivo, "fecha_emision_doc_sustento": n.fecha_emision_doc_sustento,
        }

    def _insertar_hijos(self, cur, id_nota: int, n: NotaCredito) -> None:
        for d in n.detalles:
            cur.execute(
                """INSERT INTO det_notas_credito (id_nota_credito, codigo_interno, codigo_adicional, descripcion,
                       cantidad, precio_unitario, descuento, precio_total_sin_impuestos)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
                (id_nota, d.codigo_principal, d.codigo_auxiliar, d.descripcion, d.cantidad.valor,
                 d.precio_unitario.valor, d.descuento.valor, d.precio_total_sin_impuestos.valor),
            )
            id_detalle = cur.fetchone()[0]
            for i in d.impuestos:
                cur.execute(
                    """INSERT INTO impuestos_detalles_notas_credito
                           (id_detalle, codigo, codigo_porcentaje, tarifa, base_imponible, valor)
                       VALUES (%s,%s,%s,%s,%s,%s)""",
                    (id_detalle, i.codigo, i.codigo_porcentaje, i.tarifa.valor, i.base_imponible.valor, i.valor.valor),
                )
            for a in d.detalles_adicionales:
                cur.execute(
                    "INSERT INTO detalles_adicionales_notas_credito (id_detalle, nombre, valor) VALUES (%s,%s,%s)",
                    (id_detalle, a.nombre, a.valor),
                )
        for ia in n.info_adicional:
            cur.execute(
                "INSERT INTO info_adicional_notas_credito (id_nota_credito, nombre, valor) VALUES (%s,%s,%s)",
                (id_nota, ia.nombre, ia.valor),
            )

    def _cargar_hijos(self, cur, ids: list[int]) -> dict:
        detalles = self.filas(cur, "SELECT * FROM det_notas_credito WHERE id_nota_credito = ANY(%s) ORDER BY id", ids)
        ids_detalle = [d["id"] for d in detalles]
        impuestos, adicionales = [], []
        if ids_detalle:
            impuestos = self.filas(
                cur, "SELECT * FROM impuestos_detalles_notas_credito WHERE id_detalle = ANY(%s) ORDER BY id", ids_detalle
            )
            adicionales = self.filas(
                cur, "SELECT * FROM detalles_adicionales_notas_credito WHERE id_detalle = ANY(%s) ORDER BY id", ids_detalle
            )
        return {
            "detalles": detalles,
            "impuestos": impuestos,
            "adicionales": adicionales,
            "info": self.filas(
                cur, "SELECT * FROM info_adicional_notas_credito WHERE id_nota_credito = ANY(%s) ORDER BY id", ids
            ),
        }

    def _to_entity(self, c: dict, hijos: dict) -> NotaCredito:
        detalles = [
            DetalleDocumento(
                codigo_principal=d["codigo_interno"],
                codigo_auxiliar=d["codigo_adicional"],
                descripcion=d["descripcion"],
                cantidad=CantidadPositiva(d["cantidad"]),
                precio_unitario=MontoNoNegativo(d["precio_unitario"]),
                descuento=MontoNoNegativo(d["descuento"]),
                precio_total_sin_impuestos=MontoNoNegativo(d["precio_total_sin_impuestos"]),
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
            for d in hijos["detalles"] if d["id_nota_credito"] == c["id"]
        ]
        return NotaCredito(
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
            tipo_id_comprador=TipoIdentificacion(c["tipo_id_comprador"]),
            razon_social_comprador=c["razon_social_comprador"],
            id_comprador=IdentificacionTributaria(c["id_comprador"]),
            correo_comprador=CorreoElectronico(c["correo_comprador"]) if c["correo_comprador"] else None,
            cod_doc_modificado=CodigoDocumento(c["cod_doc_modificado"]),
            num_doc_modificado=NumeroDocumentoSustento(c["num_doc_modificado"]),
            fecha_emision_doc_sustento=c["fecha_emision_doc_sustento"],
            motivo=c["motivo"],
            estado_sri=EstadoSri(c["estado_sri"]),
            propina=MontoNoNegativo(c["propina"] or 0),
            direccion_comprador=c["direccion_comprador"],
            telefono_comprador=c["telefono_comprador"],
            moneda=c["moneda"],
            mensaje_sri=c["mensaje_sri"],
            fecha_autorizacion=c["fecha_autorizacion"],
            estado_consolidacion=c["estado_consolidacion"],
            xml_enviado=c["xml_enviado"],
            xml_autorizado=c["xml_autorizado"],
            pk_cliente=c["pk_cliente"],
            detalles=detalles,
            info_adicional=[
                InfoAdicional(nombre=i["nombre"], valor=i["valor"])
                for i in hijos["info"] if i["id_nota_credito"] == c["id"]
            ],
        )
