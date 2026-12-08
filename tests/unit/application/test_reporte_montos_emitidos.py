"""Las filas del reporte de comprobantes con detalle traen subtotal, impuestos e importe total sin tocar las claves viejas."""
from __future__ import annotations

import pytest

from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveDocumentosInput
from src.application.emision.ports.documento_repository import DocumentoFiltros
from src.application.mail.ports.mail_sender import MailSender
from src.infrastructure.persistence.db.pg_emision_repository import PgEmisionRepository
from src.infrastructure.persistence.db.pg_repository import PgConnectionConfig
from tests.helpers.emision_fixtures import Emision, factura_payload
from tests.helpers.emision_tipos import TIPOS, scope_de


class _Mail(MailSender):
    def send_mail(self, mail, template, logo, context=None) -> None:
        pass


def _fila(payload: dict, caso=None):
    em = Emision(mail_sender=_Mail()) if caso is None else Emision(spec=caso.spec, repo_cls=caso.repo)
    em.receive.execute(ReceiveDocumentosInput(scope_de(em), [payload]))
    return em.repo.reporte(DocumentoFiltros(empresas=(em.id_empresa,)))[0]


@pytest.mark.unit
class TestEnMemoria:
    def test_una_factura_con_descuento_ice_y_dos_tarifas(self) -> None:
        payload = factura_payload(
            propina=1,
            detalles=[
                {"codigo_principal": "A", "descripcion": "a", "cantidad": 1, "precio_unitario": 100, "descuento": 0,
                 "precio_total_sin_impuestos": 100,
                 "impuestos": [{"codigo": 2, "codigo_porcentaje": 4, "tarifa": 15, "base_imponible": 100, "valor": 15}]},
                {"codigo_principal": "B", "descripcion": "b", "cantidad": 1, "precio_unitario": 10, "descuento": 0,
                 "precio_total_sin_impuestos": 10,
                 "impuestos": [{"codigo": 2, "codigo_porcentaje": 0, "tarifa": 0, "base_imponible": 10, "valor": 0}]},
                {"codigo_principal": "C", "descripcion": "c", "cantidad": 1, "precio_unitario": 100, "descuento": 0,
                 "precio_total_sin_impuestos": 100,
                 "impuestos": [{"codigo": 2, "codigo_porcentaje": 4, "tarifa": 15, "base_imponible": 110, "valor": 16.5},
                               {"codigo": 3, "codigo_porcentaje": 3023, "tarifa": 10, "base_imponible": 100, "valor": 10}]},
            ],
            pagos=[{"forma_pago": "01", "total": 252.5}],
        )

        fila = _fila(payload)

        assert fila["total_sin_impuestos"] == 210.0
        assert fila["total_impuestos"] == 41.5
        assert fila["importe_total"] == 252.5
        assert (fila["sub_0"], fila["sub_15"]) == (10.0, 210.0)

    def test_las_claves_de_siempre_no_cambian(self) -> None:
        fila = _fila(factura_payload())

        assert (fila["sub_15"], fila["iva"], fila["total"]) == (10.0, 1.5, 11.5)
        assert (fila["total_sin_impuestos"], fila["total_impuestos"], fila["importe_total"]) == (10.0, 1.5, 11.5)

    @pytest.mark.parametrize("caso", [t for t in TIPOS if t.nombre in ("nota_credito", "liquidacion")],
                             ids=lambda t: t.nombre)
    def test_las_notas_de_credito_y_liquidaciones_tambien(self, caso) -> None:
        fila = _fila(caso.payload(), caso)

        assert (fila["total_sin_impuestos"], fila["total_impuestos"], fila["importe_total"]) == (10.0, 1.5, 11.5)

    def test_las_notas_de_debito_ya_traian_sus_totales(self) -> None:
        caso = next(t for t in TIPOS if t.nombre == "nota_debito")

        fila = _fila(caso.payload(), caso)

        assert (fila["total_sin_impuestos"], fila["total_impuestos"], fila["total"]) == (10.0, 1.5, 11.5)


@pytest.mark.unit
def test_el_reporte_pg_de_facturas_pide_las_tres_columnas_nuevas_y_conserva_las_viejas() -> None:
    repo = PgEmisionRepository(PgConnectionConfig("h", 5432, "d", "u", "p"))

    columnas = dict(repo._columnas_reporte())

    for nueva in ("total_sin_impuestos", "total_impuestos", "importe_total"):
        assert nueva in columnas
    for vieja in ("sub_0", "sub_15", "descuento", "iva", "total"):
        assert vieja in columnas
    assert "c.propina" in columnas["importe_total"] and "SUM" in columnas["total_impuestos"]
