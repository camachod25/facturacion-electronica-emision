"""Reserva atomica del siguiente secuencial de un punto de emision (repositorio en memoria)."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest

from src.domain.errors.domain_errors import DomainValidationError, EntityNotFoundError
from src.domain.puntos_emision.entities.punto_emision import TIPOS_SECUENCIAL, PuntoEmision
from src.domain.puntos_emision.value_objects.ambiente import AmbientePuntoEmision
from src.domain.puntos_emision.value_objects.codigo import CodigoPuntoEmision
from src.domain.puntos_emision.value_objects.secuenciales import SecuencialPuntoEmision
from src.infrastructure.persistence.in_memory.in_memory_repository import InMemoryPuntosEmisionRepository


def _punto(repo: InMemoryPuntosEmisionRepository, **contadores: int) -> PuntoEmision:
    valores = {tipo: SecuencialPuntoEmision(contadores.get(tipo, 0)) for tipo in TIPOS_SECUENCIAL}
    guardado, _ = repo.upsert(PuntoEmision(
        id=None, id_establecimiento=1, punto_emision=CodigoPuntoEmision("001"), activo=True,
        ambiente=AmbientePuntoEmision(1), **valores,
    ))
    return guardado


@pytest.mark.unit
class TestReservar:
    def test_devuelve_el_siguiente_desde_cero_y_desde_un_valor_inicial(self) -> None:
        repo = InMemoryPuntosEmisionRepository()
        vacio = _punto(repo)
        repo2 = InMemoryPuntosEmisionRepository()
        avanzado = _punto(repo2, factura=15)

        assert [repo.reservar_secuencial(vacio.id, "factura") for _ in range(3)] == [1, 2, 3]
        assert repo2.reservar_secuencial(avanzado.id, "factura") == 16

    def test_solo_sube_el_contador_pedido(self) -> None:
        repo = InMemoryPuntosEmisionRepository()
        punto = _punto(repo, factura=5, nota_cred=7)

        repo.reservar_secuencial(punto.id, "nota_cred")

        guardado = repo.obtener(id=punto.id)
        assert (guardado.factura.valor, guardado.nota_cred.valor, guardado.nota_deb.valor) == (5, 8, 0)

    @pytest.mark.parametrize("tipo", TIPOS_SECUENCIAL)
    def test_funciona_con_cada_tipo(self, tipo) -> None:
        repo = InMemoryPuntosEmisionRepository()
        punto = _punto(repo)

        assert repo.reservar_secuencial(punto.id, tipo) == 1

    def test_cincuenta_hilos_obtienen_numeros_distintos_y_consecutivos(self) -> None:
        repo = InMemoryPuntosEmisionRepository()
        punto = _punto(repo)

        with ThreadPoolExecutor(max_workers=50) as pool:
            numeros = list(pool.map(lambda _: repo.reservar_secuencial(punto.id, "factura"), range(50)))

        assert sorted(numeros) == list(range(1, 51))
        assert repo.obtener(id=punto.id).factura.valor == 50

    @pytest.mark.parametrize("tipo", ["inventado", "", None, 5, "factura; DROP TABLE x"])
    def test_tipo_invalido_falla_sin_tocar_nada(self, tipo) -> None:
        repo = InMemoryPuntosEmisionRepository()
        punto = _punto(repo)

        with pytest.raises(DomainValidationError):
            repo.reservar_secuencial(punto.id, tipo)

        assert repo.obtener(id=punto.id).factura.valor == 0

    def test_punto_inexistente(self) -> None:
        with pytest.raises(EntityNotFoundError):
            InMemoryPuntosEmisionRepository().reservar_secuencial(99, "factura")

    def test_contador_agotado_falla_y_no_cambia(self) -> None:
        repo = InMemoryPuntosEmisionRepository()
        punto = _punto(repo, factura=999_999_999)

        with pytest.raises(DomainValidationError, match="Se agotó la numeración"):
            repo.reservar_secuencial(punto.id, "factura")

        assert repo.obtener(id=punto.id).factura.valor == 999_999_999

    def test_el_ultimo_numero_posible_se_puede_reservar(self) -> None:
        repo = InMemoryPuntosEmisionRepository()
        punto = _punto(repo, factura=999_999_998)

        assert repo.reservar_secuencial(punto.id, "factura") == 999_999_999
