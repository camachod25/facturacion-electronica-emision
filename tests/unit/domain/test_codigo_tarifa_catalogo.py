"""El codigo 0 de una tarifa de IVA (IVA 0 %) es valido; el de los demas catalogos sigue siendo mayor a cero."""
from __future__ import annotations

import pytest

from src.application.catalogos.dtos.create_catalogos_dto import CreateCatTarifaIvaInput
from src.domain.catalogos.value_objects.catalogo import CodigoEnteroCatalogo, CodigoTarifaCatalogo
from src.domain.errors.domain_errors import DomainValidationError


@pytest.mark.unit
class TestCodigoTarifaCatalogo:
    @pytest.mark.parametrize("valor", [0, 2, 4, 10])
    def test_acepta_el_cero_y_los_positivos(self, valor: int) -> None:
        assert int(CodigoTarifaCatalogo(valor)) == valor

    @pytest.mark.parametrize("valor", [-1, 1.5, "4", None, True])
    def test_rechaza_negativos_y_lo_que_no_es_entero(self, valor) -> None:
        with pytest.raises(DomainValidationError):
            CodigoTarifaCatalogo(valor)

    def test_el_codigo_de_los_demas_catalogos_sigue_siendo_mayor_a_cero(self) -> None:
        with pytest.raises(DomainValidationError):
            CodigoEnteroCatalogo(0)

    def test_se_puede_crear_la_tarifa_de_iva_0(self) -> None:
        tarifa = CreateCatTarifaIvaInput(codigo=0, porcentaje=0, descripcion="0%").to_domain()

        assert tarifa.codigo.valor == 0 and tarifa.porcentaje.valor == 0
