"""El RUC solo se valida por formato (13 digitos): hay RUC antiguos que no cumplen el digito verificador."""
import importlib

import pytest

from src.domain.errors.domain_errors import DomainValidationError

MODULOS = [
    ("src.domain.empresas.value_objects.ruc", "Ruc"),
    ("src.domain.emision.value_objects.ruc", "Ruc"),
]
ids = [m.split(".")[2] for m, _ in MODULOS]
# digito verificador incorrecto, tercer digito 7/8, provincia 99 y establecimiento 000
ANTIGUOS = ["0190000001002", "0170012345001", "9999999999999", "1790011674000", "0000000000000"]
INVALIDOS = ["", "123", "17900116740011", "179001167400A", "17900116740 1", "١٧٩٠٠١١٦٧٤٠٠١"]


@pytest.mark.parametrize("modulo,clase", MODULOS, ids=ids)
@pytest.mark.parametrize("ruc", ANTIGUOS)
def test_acepta_cualquier_ruc_de_13_digitos(modulo, clase, ruc):
    vo = getattr(importlib.import_module(modulo), clase)(ruc)
    assert str(vo) == ruc


@pytest.mark.parametrize("modulo,clase", MODULOS, ids=ids)
@pytest.mark.parametrize("ruc", INVALIDOS + [None, 1790011674001])
def test_rechaza_lo_que_no_son_13_digitos(modulo, clase, ruc):
    with pytest.raises(DomainValidationError):
        getattr(importlib.import_module(modulo), clase)(ruc)
