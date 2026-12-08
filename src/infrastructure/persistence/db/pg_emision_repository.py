from __future__ import annotations

import logging
from datetime import date

from src.application.emision.ports.emision_repository import EmisionRepository
from src.domain.emision.entities.componentes import (
    DetalleDocumento,
    ImpuestoDetalle,
    InfoAdicional,
    PagoDocumento,
    RetencionFacturaDetalle,
)
from src.domain.emision.entities.factura import Factura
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
from src.domain.emision.value_objects.montos import (
    CantidadPositiva,
    MontoNoNegativo,
    TarifaNoNegativa,
)
from src.infrastructure.persistence.db.pg_repository import PgConnectionConfig, psycopg2

from src.infrastructure.persistence.db.pg_documento_base import PgDocumentoRepositoryBase, TablasDocumento

logger = logging.getLogger(__name__)

_CABECERA = (
    "id, ambiente, tipo_emision, empresa, cod_doc, estab, pto_emi, secuencial, clave_acceso, fecha_emision, "
    "tipo_id_comprador, razon_social_comprador, id_comprador, direccion_comprador, telefono_comprador, "
    "correo_comprador, pk_cliente, propina, moneda, estado_sri, mensaje_sri, fecha_autorizacion, "
    "estado_consolidacion, xml_enviado, xml_autorizado, guia_remision"
)


class PgEmisionRepository(PgDocumentoRepositoryBase, EmisionRepository):
    """Facturas (cab_facturas y sus tablas hijas)."""

    tablas = TablasDocumento(
        cab="cab_facturas",
        columnas_cabecera=_CABECERA,
        hijos=(
            ("retenciones_facturas", "id_factura"),
            ("info_adicional_facturas", "id_factura"),
            ("pagos_facturas", "id_factura"),
        ),
        det="det_facturas",
        det_fk="id_factura",
        det_precio="precio_total_sin_imp",
        det_impuestos="impuestos_detalles_facturas",
        det_adicionales="detalles_adicionales_facturas",
    )

    def _borrar_hijos(self, cur, id_factura: int) -> None:
        cur.execute(
            "DELETE FROM impuestos_detalles_facturas WHERE id_detalle IN (SELECT id FROM det_facturas WHERE id_factura = %s)",
            (id_factura,),
        )
        cur.execute(
            "DELETE FROM detalles_adicionales_facturas WHERE id_detalle IN (SELECT id FROM det_facturas WHERE id_factura = %s)",
            (id_factura,),
        )
        cur.execute("DELETE FROM det_facturas WHERE id_factura = %s", (id_factura,))
        super()._borrar_hijos(cur, id_factura)

    def _valores_cabecera(self, f: Factura) -> dict:
        return {
            "ambiente": f.ambiente.valor, "tipo_emision": f.tipo_emision.valor, "empresa": f.empresa,
            "cod_doc": f.cod_doc.valor, "estab": f.estab.valor, "pto_emi": f.pto_emi.valor,
            "secuencial": f.secuencial.valor, "clave_acceso": f.clave_acceso.valor,
            "fecha_emision": f.fecha_emision, "tipo_id_comprador": f.tipo_id_comprador.valor,
            "razon_social_comprador": f.razon_social_comprador.strip(), "id_comprador": f.id_comprador.valor,
            "direccion_comprador": f.direccion_comprador, "telefono_comprador": f.telefono_comprador,
            "correo_comprador": f.correo_comprador.valor if f.correo_comprador else None, "pk_cliente": f.pk_cliente,
            "propina": f.propina.valor, "moneda": f.moneda, "estado_sri": f.estado_sri.valor,
            "mensaje_sri": f.mensaje_sri, "fecha_autorizacion": f.fecha_autorizacion,
            "estado_consolidacion": f.estado_consolidacion, "xml_enviado": f.xml_enviado,
            "xml_autorizado": f.xml_autorizado, "guia_remision": f.guia_remision,
        }

    def _insertar_hijos(self, cur, id_factura: int, f: Factura) -> None:
        for p in f.pagos:
            cur.execute(
                "INSERT INTO pagos_facturas (id_factura, forma_pago, total, plazo, unidad_tiempo) VALUES (%s,%s,%s,%s,%s)",
                (id_factura, p.forma_pago.valor, p.total.valor, p.plazo, p.unidad_tiempo),
            )
        for d in f.detalles:
            cur.execute(
                """INSERT INTO det_facturas (id_factura, codigo_principal, codigo_auxiliar, descripcion, cantidad,
                       precio_unitario, descuento, precio_total_sin_imp)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
                (id_factura, d.codigo_principal, d.codigo_auxiliar, d.descripcion, d.cantidad.valor,
                 d.precio_unitario.valor, d.descuento.valor, d.precio_total_sin_impuestos.valor),
            )
            id_detalle = cur.fetchone()[0]
            for i in d.impuestos:
                cur.execute(
                    """INSERT INTO impuestos_detalles_facturas (id_detalle, codigo, codigo_porcentaje, tarifa, base_imponible, valor)
                       VALUES (%s,%s,%s,%s,%s,%s)""",
                    (id_detalle, i.codigo, i.codigo_porcentaje, i.tarifa.valor, i.base_imponible.valor, i.valor.valor),
                )
            for a in d.detalles_adicionales:
                cur.execute(
                    "INSERT INTO detalles_adicionales_facturas (id_detalle, nombre, valor) VALUES (%s,%s,%s)",
                    (id_detalle, a.nombre, a.valor),
                )
        for r in f.retenciones:
            cur.execute(
                "INSERT INTO retenciones_facturas (id_factura, codigo, codigo_porcentaje, tarifa, valor) VALUES (%s,%s,%s,%s,%s)",
                (id_factura, r.codigo, r.codigo_porcentaje, r.tarifa.valor, r.valor.valor),
            )
        for ia in f.info_adicional:
            cur.execute(
                "INSERT INTO info_adicional_facturas (id_factura, nombre, valor) VALUES (%s,%s,%s)",
                (id_factura, ia.nombre, ia.valor),
            )

    def _cargar_hijos(self, cur, ids: list[int]) -> dict:
        filas = lambda sql: self.filas(cur, sql, ids)

        detalles = filas("SELECT * FROM det_facturas WHERE id_factura = ANY(%s) ORDER BY id")
        ids_detalle = [d["id"] for d in detalles]
        impuestos, adicionales = [], []
        if ids_detalle:
            impuestos = self.filas(cur, "SELECT * FROM impuestos_detalles_facturas WHERE id_detalle = ANY(%s) ORDER BY id", ids_detalle)
            adicionales = self.filas(cur, "SELECT * FROM detalles_adicionales_facturas WHERE id_detalle = ANY(%s) ORDER BY id", ids_detalle)
        return {
            "detalles": detalles,
            "impuestos": impuestos,
            "adicionales": adicionales,
            "pagos": filas("SELECT * FROM pagos_facturas WHERE id_factura = ANY(%s) ORDER BY id"),
            "retenciones": filas("SELECT * FROM retenciones_facturas WHERE id_factura = ANY(%s) ORDER BY id"),
            "info": filas("SELECT * FROM info_adicional_facturas WHERE id_factura = ANY(%s) ORDER BY id"),
        }

    def _to_entity(self, c: dict, hijos: dict) -> Factura:
        id_factura = c["id"]
        detalles = []
        for d in (x for x in hijos["detalles"] if x["id_factura"] == id_factura):
            detalles.append(
                DetalleDocumento(
                    codigo_principal=d["codigo_principal"],
                    codigo_auxiliar=d["codigo_auxiliar"],
                    descripcion=d["descripcion"],
                    cantidad=CantidadPositiva(d["cantidad"]),
                    precio_unitario=MontoNoNegativo(d["precio_unitario"]),
                    descuento=MontoNoNegativo(d["descuento"]),
                    precio_total_sin_impuestos=MontoNoNegativo(d["precio_total_sin_imp"]),
                    impuestos=[
                        ImpuestoDetalle(
                            codigo=int(i["codigo"]),
                            codigo_porcentaje=int(i["codigo_porcentaje"]),
                            tarifa=TarifaNoNegativa(i["tarifa"]),
                            base_imponible=MontoNoNegativo(i["base_imponible"]),
                            valor=MontoNoNegativo(i["valor"]),
                        )
                        for i in hijos["impuestos"] if i["id_detalle"] == d["id"]
                    ],
                    detalles_adicionales=[
                        InfoAdicional(nombre=a["nombre"], valor=a["valor"])
                        for a in hijos["adicionales"]
                        if a["id_detalle"] == d["id"] and a["nombre"] and a["valor"]
                    ],
                )
            )
        return Factura(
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
            estado_sri=EstadoSri(c["estado_sri"]),
            propina=MontoNoNegativo(c["propina"] or 0),
            direccion_comprador=c["direccion_comprador"],
            telefono_comprador=c["telefono_comprador"],
            pk_cliente=c["pk_cliente"],
            moneda=c["moneda"],
            mensaje_sri=c["mensaje_sri"],
            fecha_autorizacion=c["fecha_autorizacion"],
            estado_consolidacion=c["estado_consolidacion"],
            xml_enviado=c["xml_enviado"],
            xml_autorizado=c["xml_autorizado"],
            guia_remision=c["guia_remision"],
            detalles=detalles,
            pagos=[
                PagoDocumento(
                    forma_pago=CodigoCatalogo(p["forma_pago"]),
                    total=MontoNoNegativo(p["total"]),
                    plazo=p["plazo"],
                    unidad_tiempo=p["unidad_tiempo"],
                )
                for p in hijos["pagos"] if p["id_factura"] == id_factura
            ],
            retenciones=[
                RetencionFacturaDetalle(
                    codigo=int(r["codigo"]),
                    tarifa=TarifaNoNegativa(r["tarifa"]),
                    valor=MontoNoNegativo(r["valor"]),
                    codigo_porcentaje=r["codigo_porcentaje"],
                )
                for r in hijos["retenciones"] if r["id_factura"] == id_factura
            ],
            info_adicional=[
                InfoAdicional(nombre=i["nombre"], valor=i["valor"])
                for i in hijos["info"] if i["id_factura"] == id_factura
            ],
        )
