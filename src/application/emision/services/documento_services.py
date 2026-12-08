from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.application.emision.specs import DocumentoSpec
from src.application.emision.use_cases.documento.authorize_documentos_sri import AuthorizeDocumentosSRIUseCase
from src.application.emision.use_cases.documento.avanzar_documento import AvanzarDocumentoUseCase
from src.application.emision.use_cases.documento.create_xml_documentos import CreateXMLDocumentosUseCase
from src.application.emision.use_cases.documento.emitir_documentos import EmitirDocumentosUseCase
from src.application.emision.use_cases.documento.export_documentos import ExportEmitidosUseCase
from src.application.emision.use_cases.documento.get_documento_archivo import GetDocumentoArchivoUseCase
from src.application.emision.use_cases.documento.list_documentos import ListEmitidosUseCase
from src.application.emision.use_cases.documento.manage_documentos import (
    AnularDocumentoUseCase,
    ConsolidarDocumentoUseCase,
    ConsultarEmitidasUseCase,
)
from src.application.emision.use_cases.documento.receive_documentos import ReceiveDocumentosUseCase
from src.application.emision.use_cases.documento.send_documentos_sri import SendDocumentosSRIUseCase
from src.application.emision.use_cases.documento.send_email_documentos import SendEmailDocumentosUseCase
from src.application.emision.use_cases.documento.upsert_documento import UpsertDocumentoUseCase


@dataclass
class DocumentoServices:
    """Todos los casos de uso de un tipo de comprobante emitido (los usan las rutas y las tareas)."""

    spec: DocumentoSpec
    repository: Any
    receive: ReceiveDocumentosUseCase
    create_xml: CreateXMLDocumentosUseCase
    send_sri: SendDocumentosSRIUseCase
    authorize: AuthorizeDocumentosSRIUseCase
    send_email: SendEmailDocumentosUseCase
    consultar: ConsultarEmitidasUseCase
    consolidar: ConsolidarDocumentoUseCase
    anular: AnularDocumentoUseCase
    listar: ListEmitidosUseCase
    exportar: ExportEmitidosUseCase
    archivo: GetDocumentoArchivoUseCase
    emitir: EmitirDocumentosUseCase
    upsert: UpsertDocumentoUseCase
    avanzar: AvanzarDocumentoUseCase
