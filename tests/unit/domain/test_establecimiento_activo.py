from __future__ import annotations

import pytest

from src.domain.errors.domain_errors import DomainValidationError
from src.domain.establecimientos.entities.establecimiento import Establecimiento
from src.domain.establecimientos.value_objects.alias import AliasEstablecimiento
from src.domain.establecimientos.value_objects.codigo import CodigoEstablecimiento
from src.domain.establecimientos.value_objects.direccion import DireccionEstablecimiento


def _establecimiento(**extra) -> Establecimiento:
    return Establecimiento(
        id=None,
        id_empresa=1,
        establecimiento=CodigoEstablecimiento("001"),
        alias=AliasEstablecimiento("Matriz"),
        direccion=DireccionEstablecimiento("Centro"),
        **extra,
    )


@pytest.mark.unit
def test_establecimiento_es_activo_por_defecto() -> None:
    assert _establecimiento().activo is True


@pytest.mark.unit
def test_establecimiento_acepta_inactivo() -> None:
    assert _establecimiento(activo=False).activo is False


@pytest.mark.unit
@pytest.mark.parametrize("valor", [1, "true", None])
def test_establecimiento_rechaza_activo_que_no_es_bool(valor) -> None:
    with pytest.raises(DomainValidationError):
        _establecimiento(activo=valor)
