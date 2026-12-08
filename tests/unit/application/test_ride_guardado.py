"""El RIDE se guarda en el storage junto al XML y, si ya existe, se entrega el guardado sin volver a armarlo."""
from __future__ import annotations

import base64
from pathlib import Path

import pytest

from src.application.emision.services.ride_builder import RideBuilder, borrar_ride_guardado
from src.domain.errors.domain_errors import DomainValidationError
from src.infrastructure.adapters.pdf.jinja_renderer import JinjaPDFRenderer
from tests.helpers.emision_fixtures import FakeFileStorage

ROOT = Path(__file__).resolve().parents[3]
RUTA_XML = "/emitidos/0190000001001/facturas/autorizadas/123_aut.xml"
RUTA_PDF = "/emitidos/0190000001001/facturas/autorizadas/123_aut.pdf"


class _RideContado(RideBuilder):
    """Cuenta cuantas veces se arma el RIDE de verdad."""

    def __init__(self, file_storage) -> None:
        super().__init__(file_storage=file_storage, pdf_renderer=None)
        self.armados = 0

    def build(self, xml_b64, logo, clave_acceso) -> str:
        self.armados += 1
        return base64.b64encode(f"%PDF-{self.armados}".encode()).decode()


def _storage_con_xml() -> FakeFileStorage:
    storage = FakeFileStorage()
    storage.save_file(base64.b64encode(b"<autorizacion/>").decode(), RUTA_XML, "application/xml")
    return storage


def test_ruta_ride_cambia_la_extension_del_xml() -> None:
    assert RideBuilder.ruta_ride(RUTA_XML) == RUTA_PDF
    assert RideBuilder.ruta_ride("/recibidos/x/123.XML") == "/recibidos/x/123.pdf"
    assert RideBuilder.ruta_ride("/recibidos/x/123") == "/recibidos/x/123.pdf"


def test_primera_descarga_arma_y_guarda_la_siguiente_entrega_el_guardado() -> None:
    storage = _storage_con_xml()
    ride = _RideContado(storage)

    primero = ride.build_desde_storage(RUTA_XML, None, "123")
    guardado = storage.download_file(RUTA_PDF)
    assert guardado is not None and guardado.b64 == primero
    assert guardado.mime_type == "application/pdf"

    segundo = ride.build_desde_storage(RUTA_XML, None, "123")
    assert segundo == primero
    assert ride.armados == 1


def test_si_no_se_puede_guardar_igual_entrega_el_ride() -> None:
    storage = _storage_con_xml()

    def _falla(**_kwargs):
        raise RuntimeError("storage caido")

    ride = _RideContado(storage)
    storage.save_file = _falla  # type: ignore[method-assign]
    assert base64.b64decode(ride.build_desde_storage(RUTA_XML, None, "123")) == b"%PDF-1"


def test_sin_xml_en_el_storage_es_error_de_validacion() -> None:
    with pytest.raises(DomainValidationError):
        _RideContado(FakeFileStorage()).build_desde_storage(RUTA_XML, None, "123")


def test_borrar_ride_guardado_lo_regenera_y_no_falla_si_no_existe() -> None:
    storage = _storage_con_xml()
    ride = _RideContado(storage)
    ride.build_desde_storage(RUTA_XML, None, "123")

    borrar_ride_guardado(storage, RUTA_XML)
    assert storage.download_file(RUTA_PDF) is None
    borrar_ride_guardado(storage, RUTA_XML)  # ya no existe: no lanza

    ride.build_desde_storage(RUTA_XML, None, "123")
    assert ride.armados == 2


@pytest.mark.parametrize(
    "cod_doc, raiz",
    [
        ("01", "factura"),
        ("03", "liquidacionCompra"),
        ("04", "notaCredito"),
        ("05", "notaDebito"),
        ("06", "guiaRemision"),
        ("07", "comprobanteRetencion"),
    ],
)
def test_plantillas_dejan_en_blanco_las_secciones_que_no_vienen_en_el_xml(cod_doc: str, raiz: str) -> None:
    """Un XML solo con infoTributaria (sin info del comprobante, detalles, pagos ni infoAdicional) no rompe."""
    renderer = JinjaPDFRenderer(templates_dir=ROOT / "templates")
    contexto = {
        "datos": {raiz: {"infoTributaria": {"codDoc": cod_doc, "ruc": "0190000001001"}, "infoAdicional": None}},
        "logo_base64": "",
        "codbarras_base64": "",
    }
    html = renderer.render_html(f"template-{cod_doc}.html", contexto)
    assert "0190000001001" in html
