from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from src.domain.files.entities.file import File


class FileStorage(ABC):
    """Puerto de salida para guardar, eliminar y descargar los documentos del SRI"""

    @abstractmethod
    def save_file(
        self,
        b64: str,
        ruta: str,
        mime_type: str
    ) -> None:
        """Guarda o actualiza el archivo en el storage"""

    @abstractmethod
    def download_file(
        self,
        ruta: str
    ) -> Optional[File]:
        """Descarga el archivo guardado en el storage"""

    @abstractmethod
    def delete_file(
        self,
        ruta: str
    ) -> None:
        """Elimina el archivo del storage"""

    def exists(self, ruta: str) -> bool:
        """Si hay un archivo en la ruta. Los adaptadores pueden resolverlo sin descargar el contenido."""
        return self.download_file(ruta) is not None
