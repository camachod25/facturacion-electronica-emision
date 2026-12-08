# src/infrastructure/adapters/pdf/jinja_renderer.py
from __future__ import annotations

from pathlib import Path
import base64

from jinja2 import ChainableUndefined, Environment, FileSystemLoader, select_autoescape
from weasyprint import HTML

from src.application.files.ports.pdf_renderer import PDFRenderer


class _SeccionFaltante(ChainableUndefined):
    """Valor de una seccion o campo que no vino en el XML: se pinta en blanco en vez de romper el RIDE.

    Algunos XML del SRI llegan sin secciones (infoAdicional, pagos, infoFactura...). Con esto la plantilla puede
    encadenar atributos (`datos.factura.infoAdicional.campoAdicional`), recorrerlos, compararlos o usarlos en
    operaciones numericas sin lanzar UndefinedError: el resultado es vacio (texto) o 0 (numeros).
    """

    __slots__ = ()

    def __int__(self) -> int:
        return 0

    def __float__(self) -> float:
        return 0.0

    def __complex__(self) -> complex:
        return 0j

    def _como_cero(self, *_args, **_kwargs):
        return 0

    def _otro(self, other):
        return other

    def _falso(self, _other):
        return False

    __add__ = __radd__ = __sub__ = __rsub__ = _otro
    __mul__ = __rmul__ = __truediv__ = __rtruediv__ = _como_cero
    __floordiv__ = __rfloordiv__ = __mod__ = __rmod__ = __pow__ = __rpow__ = _como_cero
    __neg__ = __pos__ = _como_cero
    __lt__ = __le__ = __gt__ = __ge__ = _falso


class JinjaPDFRenderer(PDFRenderer):
    def __init__(self, templates_dir: str | Path) -> None:
        self._templates_dir = Path(templates_dir)
        self._env = Environment(
            loader=FileSystemLoader(str(self._templates_dir)),
            autoescape=select_autoescape(["html", "xml"]),
            undefined=_SeccionFaltante,
        )

    def render_html(self, template: str, context: dict) -> str:
        tpl = self._env.get_template(template)
        return tpl.render(**context)

    def render_pdf(self, template: str, context: dict) -> str:
        html_content = self.render_html(template, context)
        pdf_bytes = HTML(string=html_content).write_pdf()
        return base64.b64encode(pdf_bytes).decode("utf-8")
