from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.establecimientos.entities.establecimiento import Establecimiento


class EstablecimientosRepository(ABC):
    """Puerto de salida para persistencia y consulta de establecimientos."""

    @abstractmethod
    def upsert(self, establecimiento: Establecimiento) -> tuple[Establecimiento, bool]:
        """Guarda o actualiza un establecimiento."""

    @abstractmethod
    def obtener(
        self,
        id: int | None = None,
        id_empresa: int | None = None,
        establecimiento: str | None = None,
    ) -> Establecimiento | None:
        """Obtiene un establecimiento por id o por clave natural."""

    @abstractmethod
    def listar(
        self,
        page: int = 1,
        limit: int = 20,
        id_empresa: int | None = None,
        establecimiento: str | None = None,
        alias: str | None = None,
        direccion: str | None = None,
    ) -> list[Establecimiento]:
        """Lista establecimientos aplicando filtros opcionales."""

    @abstractmethod
    def contar(
        self,
        id_empresa: int | None = None,
        establecimiento: str | None = None,
        alias: str | None = None,
        direccion: str | None = None,
    ) -> int:
        """Cuenta establecimientos aplicando filtros opcionales."""

    @abstractmethod
    def eliminar(
        self,
        id: int | None = None,
        id_empresa: int | None = None,
        establecimiento: str | None = None,
    ) -> None:
        """Elimina un establecimiento por id o por clave natural."""
