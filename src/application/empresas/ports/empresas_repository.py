from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.empresas.entities.empresa import Empresa


class EmpresasRepository(ABC):
    """Puerto de salida para persistencia y consulta de empresas."""

    @abstractmethod
    def upsert(self, empresa: Empresa) -> tuple[Empresa, bool]:
        """Guarda o actualiza una empresa.

        Retorna la empresa persistida y una bandera `upserted`:
        - True si se creo
        - False si se actualizo
        """

    @abstractmethod
    def obtener(
        self,
        id: int | None = None,
        ruc: str | None = None,
    ) -> Empresa | None:
        """Obtiene una empresa por id o ruc."""

    @abstractmethod
    def listar(
        self,
        page: int = 1,
        limit: int = 20,
        ruc: str | None = None,
        razon_social: str | None = None,
        direccion_matriz: str | None = None,
        correo: str | None = None,
        telefono: str | None = None,
        nombre_comercial: str | None = None,
        contribuyente_especial: str | None = None,
        obligado_contabilidad: str | None = None,
        contribuyente_rimpe: str | None = None,
        agente_retencion: int | None = None,
        gran_contribuyente: str | None = None,
    ) -> list[Empresa]:
        """Lista empresas aplicando filtros opcionales."""

    @abstractmethod
    def contar(
        self,
        ruc: str | None = None,
        razon_social: str | None = None,
        direccion_matriz: str | None = None,
        correo: str | None = None,
        telefono: str | None = None,
        nombre_comercial: str | None = None,
        contribuyente_especial: str | None = None,
        obligado_contabilidad: str | None = None,
        contribuyente_rimpe: str | None = None,
        agente_retencion: int | None = None,
        gran_contribuyente: str | None = None,
    ) -> int:
        """Cuenta empresas aplicando filtros opcionales."""

    @abstractmethod
    def guardar_clave_firma(self, id: int, clave_cifrada: str | None) -> None:
        """Guarda (o borra con None) la clave cifrada de la firma. EntityNotFoundError si la empresa no existe.

        Es la unica forma de escribirla: `upsert` no la cambia en una empresa existente ni la pone en una nueva.
        """

    @abstractmethod
    def reemplazar_clave_firma(self, id: int, actual: str, nueva: str) -> bool:
        """Cambia la clave cifrada solo si sigue siendo `actual` (para la rotacion). True si la cambio."""

    @abstractmethod
    def eliminar(
        self,
        id: int | None = None,
        ruc: str | None = None,
    ) -> None:
        """Elimina una empresa por id o ruc."""
