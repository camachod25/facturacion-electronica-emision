from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from src.application.emision.ports.documento_repository import DocumentoEmitidoRepository
from src.application.emision.services.documento_archivos import DocumentoArchivos
from src.application.emision.services.empresa_resolver import EmpresaResolver
from src.application.emision.specs import DocumentoSpec
from src.domain.errors.domain_errors import DomainValidationError, EntityNotFoundError
from src.shared.result import Result


@dataclass(frozen=True)
class DocumentoArchivoOutput:
    clave_acceso: str
    tipo: str          # 'xml' | 'ride'
    contenido: str     # base64
    mime_type: str


@dataclass
class GetDocumentoArchivoUseCase:
    """XML autorizado o RIDE de un documento por su clave de acceso."""

    spec: DocumentoSpec
    resolver: EmpresaResolver
    repository: DocumentoEmitidoRepository
    archivos: DocumentoArchivos

    def execute(
        self,
        clave_acceso: str | None,
        tipo: Literal["xml", "ride"],
    ) -> Result[DocumentoArchivoOutput]:
        try:
            if not clave_acceso:
                raise DomainValidationError("clave_acceso es obligatorio")
            if tipo not in ("xml", "ride"):
                raise DomainValidationError("tipo debe ser 'xml' o 'ride'.")

            doc = self.repository.obtener(clave_acceso=clave_acceso)
            if doc is None:
                raise EntityNotFoundError(self.spec.singular.capitalize(), clave_acceso)

            if tipo == "xml":
                return Result.ok(
                    DocumentoArchivoOutput(clave_acceso, "xml", self.archivos.xml_autorizado(doc).b64, "application/xml")
                )
            return Result.ok(DocumentoArchivoOutput(clave_acceso, "ride", self.archivos.ride(doc), "application/pdf"))
        except Exception as exc:
            return Result.from_exception(exc)
