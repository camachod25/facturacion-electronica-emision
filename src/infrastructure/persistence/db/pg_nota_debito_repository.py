from __future__ import annotations

from decimal import Decimal
from typing import Any

from src.application.emision.ports.documento_repository import NotaDeSustento

from src.domain.emision.entities.componentes import ImpuestoDetalle, InfoAdicional, MotivoNotaDebito, PagoDocumento
from src.domain.emision.entities.nota_debito import NotaDebito
from src.domain.emision.value_objects.contacto import CorreoElectronico, EstadoSri
from src.domain.emision.value_objects.identificadores import (
    Ambiente,
    ClaveAcceso,
    CodigoCatalogo,
    CodigoDocumento,
    Establecimiento,
    IdentificacionTributaria,
    NumeroDocumentoSustento,
    PuntoEmision,
    Secuencial,
    TipoEmision,
    TipoIdentificacion,
)
from src.domain.emision.value_objects.montos import MontoNoNegativo, TarifaNoNegativa
from src.infrastructure.persistence.db.pg_documento_base import PgDocumentoRepositoryBase, TablasDocumento

_CABECERA = (
    "id, ambiente, tipo_emision, empresa, cod_doc, estab, pto_emi, secuencial, clave_acceso, fecha_emision, "
    "tipo_id_comprador, razon_social_comprador, id_comprador, direccion_comprador, telefono_comprador, "
    "correo_comprador, cod_doc_modificado, num_doc_modificado, fecha_emision_doc_sustento, estado_sri, "
    "mensaje_sri, fecha_autorizacion, estado_consolidacion, xml_enviado, xml_autorizado, pk_cliente, motivo"
)

_SUB_BASE = "SELECT COALESCE(SUM(i.base_imponible), 0) FROM impuestos_notas_debito i WHERE i.id_nota_debito = c.id"
_SUB_IMP = "SELECT COALESCE(SUM(i.valor), 0) FROM impuestos_notas_debito i WHERE i.id_nota_debito = c.id"


class PgNotaDebitoRepository(PgDocumentoRepositoryBase):
    """Notas de debito (cab_notas_debito y sus tablas hijas)."""

    tablas = TablasDocumento(
        cab="cab_notas_debito",
        columnas_cabecera=_CABECERA,
        hijos=(
            ("impuestos_notas_debito", "id_nota_debito"),
            ("pagos_notas_debito", "id_nota_debito"),
            ("motivos_nota_debito", "id_nota_debito"),
            ("info_adicional_notas_debito", "id_nota_debito"),
        ),
    )

    def notas_de_debito_de(self, empresa: int, numero_factura: str) -> list[NotaDeSustento]:
        sql = (
            f"SELECT c.clave_acceso, c.estado_sri, (({_SUB_BASE}) + ({_SUB_IMP})), c.fecha_emision, "
            f"{self._num_sql()} FROM {self.tablas.cab} c "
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

    def _valores_cabecera(self, n: NotaDebito) -> dict[str, Any]:
        return {
            "ambiente": n.ambiente.valor, "tipo_emision": n.tipo_emision.valor, "empresa": n.empresa,
            "cod_doc": n.cod_doc.valor, "estab": n.estab.valor, "pto_emi": n.pto_emi.valor,
            "secuencial": n.secuencial.valor, "clave_acceso": n.clave_acceso.valor,
            "fecha_emision": n.fecha_emision, "tipo_id_comprador": n.tipo_id_comprador.valor,
            "razon_social_comprador": n.razon_social_comprador.strip(), "id_comprador": n.id_comprador.valor,
            "direccion_comprador": n.direccion_comprador, "telefono_comprador": n.telefono_comprador,
            "correo_comprador": n.correo_comprador.valor if n.correo_comprador else None, "cod_doc_modificado": n.cod_doc_modificado.valor,
            "num_doc_modificado": n.num_doc_modificado.valor,
            "fecha_emision_doc_sustento": n.fecha_emision_doc_sustento, "estado_sri": n.estado_sri.valor,
            "mensaje_sri": n.mensaje_sri, "fecha_autorizacion": n.fecha_autorizacion,
            "estado_consolidacion": n.estado_consolidacion, "xml_enviado": n.xml_enviado,
            "xml_autorizado": n.xml_autorizado, "pk_cliente": n.pk_cliente, "motivo": n.motivo,
        }

    def _insertar_hijos(self, cur, id_nota: int, n: NotaDebito) -> None:
        for i in n.impuestos:
            cur.execute(
                """INSERT INTO impuestos_notas_debito
                       (id_nota_debito, codigo, codigo_porcentaje, tarifa, base_imponible, valor)
                   VALUES (%s,%s,%s,%s,%s,%s)""",
                (id_nota, i.codigo, i.codigo_porcentaje, i.tarifa.valor, i.base_imponible.valor, i.valor.valor),
            )
        for p in n.pagos:
            cur.execute(
                "INSERT INTO pagos_notas_debito (id_nota_debito, forma_pago, total, plazo, unidad_tiempo) VALUES (%s,%s,%s,%s,%s)",
                (id_nota, p.forma_pago.valor, p.total.valor, p.plazo, p.unidad_tiempo),
            )
        for m in n.motivos:
            cur.execute(
                "INSERT INTO motivos_nota_debito (id_nota_debito, razon, valor) VALUES (%s,%s,%s)",
                (id_nota, m.razon, m.valor.valor),
            )
        for ia in n.info_adicional:
            cur.execute(
                "INSERT INTO info_adicional_notas_debito (id_nota_debito, nombre, valor) VALUES (%s,%s,%s)",
                (id_nota, ia.nombre, ia.valor),
            )

    def _cargar_hijos(self, cur, ids: list[int]) -> dict:
        def hijos(tabla: str) -> list[dict]:
            return self.filas(cur, f"SELECT * FROM {tabla} WHERE id_nota_debito = ANY(%s) ORDER BY id", ids)

        return {
            "impuestos": hijos("impuestos_notas_debito"),
            "pagos": hijos("pagos_notas_debito"),
            "motivos": hijos("motivos_nota_debito"),
            "info": hijos("info_adicional_notas_debito"),
        }

    def _to_entity(self, c: dict, hijos: dict) -> NotaDebito:
        mias = lambda clave: [h for h in hijos[clave] if h["id_nota_debito"] == c["id"]]
        return NotaDebito(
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
            direccion_comprador=c["direccion_comprador"],
            telefono_comprador=c["telefono_comprador"],
            mensaje_sri=c["mensaje_sri"],
            fecha_autorizacion=c["fecha_autorizacion"],
            estado_consolidacion=c["estado_consolidacion"],
            xml_enviado=c["xml_enviado"],
            xml_autorizado=c["xml_autorizado"],
            pk_cliente=c["pk_cliente"],
            impuestos=[
                ImpuestoDetalle(
                    codigo=int(i["codigo"]), codigo_porcentaje=int(i["codigo_porcentaje"]),
                    tarifa=TarifaNoNegativa(i["tarifa"]), base_imponible=MontoNoNegativo(i["base_imponible"]),
                    valor=MontoNoNegativo(i["valor"]),
                )
                for i in mias("impuestos")
            ],
            motivos=[MotivoNotaDebito(razon=m["razon"], valor=MontoNoNegativo(m["valor"])) for m in mias("motivos")],
            pagos=[
                PagoDocumento(
                    forma_pago=CodigoCatalogo(p["forma_pago"]), total=MontoNoNegativo(p["total"]),
                    plazo=p["plazo"], unidad_tiempo=p["unidad_tiempo"],
                )
                for p in mias("pagos")
            ],
            info_adicional=[InfoAdicional(nombre=i["nombre"], valor=i["valor"]) for i in mias("info")],
        )

    # ---- reporte propio: la nota de debito no tiene detalles, solo impuestos a nivel de documento
    def _columnas_reporte(self) -> list[tuple[str, str]]:
        return [
            ("ambiente", "a.nombre"), ("ruc", "e.ruc"), ("razon_social", "e.razon_social"),
            ("fecha_emision", "to_char(c.fecha_emision, 'DD-MM-YYYY')"),
            ("clave_acceso", "c.clave_acceso"), ("estado_sri", "c.estado_sri"), ("numero", self._num_sql()),
            ("emitido_a", "c.razon_social_comprador"), ("id_comprador", "c.id_comprador"),
            ("mensaje_sri", "c.mensaje_sri"),
            ("total_sin_impuestos", f"({_SUB_BASE})"), ("total_impuestos", f"({_SUB_IMP})"),
            ("total", f"(({_SUB_BASE}) + ({_SUB_IMP}))"),
        ]

    def _columnas_totales(self) -> list[tuple[str, str]]:
        return [
            ("tot_base", f"({_SUB_BASE})"), ("tot_impuestos", f"({_SUB_IMP})"),
            ("tot", f"(({_SUB_BASE}) + ({_SUB_IMP}))"),
        ]
