from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.puntos_emision.entities.punto_emision import PuntoEmision


class PuntosEmisionRepository(ABC):
    """Puerto de salida para persistencia y consulta de puntos de emision."""

    @abstractmethod
    def upsert(self, punto_emision: PuntoEmision) -> tuple[PuntoEmision, bool]:
        """Guarda o actualiza un punto de emision."""

    @abstractmethod
    def obtener(
        self,
        id: int | None = None,
        id_establecimiento: int | None = None,
        punto_emision: str | None = None,
        ambiente: int | None = None,
    ) -> PuntoEmision | None:
        """Obtiene un punto de emision por id o por clave natural (establecimiento, codigo y, si se da, ambiente)."""

    @abstractmethod
    def listar(
        self,
        page: int = 1,
        limit: int = 20,
        id_establecimiento: int | None = None,
        punto_emision: str | None = None,
        activo: bool | None = None,
        ambiente: int | None = None,
        info_adicional: str | None = None,
    ) -> list[PuntoEmision]:
        """Lista puntos de emision aplicando filtros opcionales."""

    @abstractmethod
    def contar(
        self,
        id_establecimiento: int | None = None,
        punto_emision: str | None = None,
        activo: bool | None = None,
        ambiente: int | None = None,
        info_adicional: str | None = None,
    ) -> int:
        """Cuenta puntos de emision aplicando filtros opcionales."""

    @abstractmethod
    def reservar_secuencial(self, id: int, tipo: str) -> int:
        """Suma uno al contador `tipo` del punto de forma atomica y devuelve el valor nuevo (el numero a usar).

        `tipo` fuera de `TIPOS_SECUENCIAL` o contador agotado (999 999 999) lanza `DomainValidationError`; un punto
        inexistente lanza `EntityNotFoundError`. Dos reservas simultaneas nunca devuelven el mismo numero.
        """

    @abstractmethod
    def eliminar(
        self,
        id: int | None = None,
        id_establecimiento: int | None = None,
        punto_emision: str | None = None,
    ) -> None:
        """Elimina un punto de emision por id o por clave natural."""
