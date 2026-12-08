from __future__ import annotations

import pytest

from src.domain.empresas.value_objects.regimen_texto import RegimenEmpresa
from src.domain.errors.domain_errors import DomainValidationError


@pytest.mark.unit
def test_regimen_se_recorta() -> None:
    assert RegimenEmpresa("  Negocio Popular ").valor == "Negocio Popular"
    assert str(RegimenEmpresa("  Negocio Popular ")) == "Negocio Popular"


@pytest.mark.unit
@pytest.mark.parametrize("valor", ["", "   "])
def test_regimen_vacio_o_solo_espacios_es_invalido(valor: str) -> None:
    with pytest.raises(DomainValidationError, match="regimen"):
        RegimenEmpresa(valor)


@pytest.mark.unit
def test_regimen_de_101_caracteres_es_invalido() -> None:
    with pytest.raises(DomainValidationError, match="regimen"):
        RegimenEmpresa("a" * 101)


@pytest.mark.unit
def test_regimen_de_100_caracteres_es_valido() -> None:
    assert RegimenEmpresa("a" * 100).valor == "a" * 100
