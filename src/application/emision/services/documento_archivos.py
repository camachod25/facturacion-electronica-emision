from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.application.emision.services.ride_builder import RideBuilder
from src.application.empresas.ports.empresas_repository import EmpresasRepository
from src.application.files.ports.file_storage import FileStorage
from src.domain.errors.domain_errors import DomainValidationError
from src.domain.files.entities.file import File


@dataclass
class DocumentoArchivos:
    """XML autorizado y RIDE de un comprobante emitido (cualquier tipo)."""

    file_storage: FileStorage
    ride_builder: RideBuilder
    empresas_repository: EmpresasRepository

    @staticmethod
    def _validar_autorizado(documento: Any) -> None:
        if documento.estado_sri.valor != "AUTORIZADO" or not documento.xml_autorizado:
            raise DomainValidationError("el documento no ha sido autorizado aún")

    def xml_autorizado(self, documento: Any) -> File:
        self._validar_autorizado(documento)
        archivo = self.file_storage.download_file(documento.xml_autorizado)
        if archivo is None or not archivo.b64:
            raise DomainValidationError("No se encontró el XML autorizado en el almacenamiento.")
        return archivo

    def ride(self, documento: Any) -> str:
        """RIDE del comprobante: el guardado en el storage si ya se genero; si no, se arma y se guarda."""
        self._validar_autorizado(documento)
        empresa = self.empresas_repository.obtener(id=documento.empresa)
        return self.ride_builder.build_desde_storage(
            documento.xml_autorizado, empresa.logo.valor if empresa else None, documento.clave_acceso.valor
        )
