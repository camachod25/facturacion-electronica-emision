from __future__ import annotations

from src.application.establecimientos.ports.establecimientos_repository import EstablecimientosRepository
from src.application.puntos_emision.ports.puntos_emision_repository import PuntosEmisionRepository

_TAMANO_PAGINA = 100


def _paginas(listar, **filtros):
    page = 1
    while True:
        items = listar(page=page, limit=_TAMANO_PAGINA, **filtros)
        yield from items
        if len(items) < _TAMANO_PAGINA:
            return
        page += 1


def puntos_activos_usables(
    establecimientos: EstablecimientosRepository,
    puntos: PuntosEmisionRepository,
    id_empresa: int,
    excluyendo_establecimiento: int | None = None,
    excluyendo_punto: int | None = None,
) -> int:
    """Cuenta los puntos activos de establecimientos activos de la empresa, sin contar lo excluido."""
    total = 0
    for establecimiento in _paginas(establecimientos.listar, id_empresa=id_empresa):
        if not establecimiento.activo or establecimiento.id == excluyendo_establecimiento:
            continue
        for punto in _paginas(puntos.listar, id_establecimiento=establecimiento.id, activo=True):
            if punto.id != excluyendo_punto:
                total += 1
    return total


def quedaria_sin_puntos_activos(
    establecimientos: EstablecimientosRepository,
    puntos: PuntosEmisionRepository,
    id_empresa: int,
    excluyendo_establecimiento: int | None = None,
    excluyendo_punto: int | None = None,
) -> bool:
    """True si la empresa tiene puntos activos usables y, quitando lo excluido, no le quedaria ninguno."""
    if puntos_activos_usables(establecimientos, puntos, id_empresa) == 0:
        return False
    return (
        puntos_activos_usables(
            establecimientos, puntos, id_empresa, excluyendo_establecimiento, excluyendo_punto
        )
        == 0
    )
