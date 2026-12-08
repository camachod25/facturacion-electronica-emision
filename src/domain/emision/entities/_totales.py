from __future__ import annotations

from collections import defaultdict
from decimal import Decimal


def _dec(valor: float | int) -> Decimal:
    # Decimal sobre el texto del float para no arrastrar error binario.
    return Decimal(str(valor))


class TotalesDetalleMixin:
    """Totales de un comprobante con `detalles` (cada uno con `impuestos`): factura, nota de credito, liquidacion."""

    detalles: list

    def total_sin_impuestos(self) -> Decimal:
        return sum((_dec(d.precio_total_sin_impuestos.valor) for d in self.detalles), start=Decimal("0"))

    def total_descuento(self) -> Decimal:
        return sum((_dec(d.descuento.valor) for d in self.detalles), start=Decimal("0"))

    def total_impuestos(self) -> dict[tuple[str, str], dict[str, Decimal | None]]:
        """Impuestos agrupados por (codigo, codigo_porcentaje) en el orden en que aparecen."""
        agrupado: dict[tuple[str, str], dict[str, Decimal | None]] = defaultdict(
            lambda: {"base": Decimal("0"), "valor": Decimal("0"), "tarifa": None}
        )
        for detalle in self.detalles:
            for imp in detalle.impuestos:
                grupo = agrupado[(str(imp.codigo), str(imp.codigo_porcentaje))]
                grupo["base"] += _dec(imp.base_imponible.valor)
                grupo["valor"] += _dec(imp.valor.valor)
                grupo["tarifa"] = _dec(imp.tarifa.valor)
        return dict(agrupado)

    def total_valor_impuestos(self) -> Decimal:
        return sum((g["valor"] for g in self.total_impuestos().values()), start=Decimal("0"))
