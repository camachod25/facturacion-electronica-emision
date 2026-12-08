from __future__ import annotations

import base64
from io import BytesIO

from src.application.files.ports.barcode_creator import BarcodeCreator
from src.domain.errors.domain_errors import DomainValidationError

try:
    import barcode
    from barcode.writer import ImageWriter
except Exception:  # pragma: no cover
    barcode = None
    ImageWriter = None


class PythonBarcodeCreator(BarcodeCreator):
    """Implementacion de BarcodeCreator con python-barcode."""

    def create_code128_b64(self, value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise DomainValidationError("El valor para generar el codigo de barras es obligatorio.")
        if barcode is None or ImageWriter is None:
            raise RuntimeError(
                "Falta dependencia python-barcode/Pillow para generar codigos de barras."
            )

        buffer = BytesIO()
        code128 = barcode.get("code128", value.strip(), writer=ImageWriter())
        code128.write(
            buffer,
            options={
                "module_width": 0.22,
                "module_height": 10.0,
                "quiet_zone": 1.0,
                "font_size": 8,
                "text_distance": 1.0,
                "write_text": False,
                "dpi": 300,
            },
        )

        return base64.b64encode(buffer.getvalue()).decode("utf-8")
