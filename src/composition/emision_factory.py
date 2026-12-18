from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.application.empresas.ports.cifrador_claves import CifradorClaves, CifradorDeshabilitado
from src.application.emision.ports.clave_acceso_generator import ClaveAccesoGenerator
from src.application.emision.ports.documento_repository import DocumentoEmitidoRepository
from src.application.emision.ports.report_exporter import ReportExporter
from src.application.emision.ports.sri_comprobantes_gateway import SRIComprobantesGateway
from src.application.emision.ports.xml_generator import XMLGenerator
from src.application.emision.ports.xml_signer import XMLSigner
from src.application.emision.services.documento_archivos import DocumentoArchivos
from src.application.emision.services.documento_services import DocumentoServices
from src.application.emision.services.empresa_resolver import EmpresaResolver
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveDocumentosInput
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
from src.application.establecimientos.ports.establecimientos_repository import EstablecimientosRepository
from src.application.files.ports.file_storage import FileStorage
from src.application.logs.ports.activity_logger import ActivityLogger
from src.application.mail.ports.mail_sender import MailSender
from src.application.rides.ports.cola_rides import ColaRides, ColaRidesNula
from src.application.puntos_emision.ports.puntos_emision_repository import PuntosEmisionRepository
from src.application.empresas.ports.empresas_repository import EmpresasRepository


@dataclass
class EmisionDeps:
    """Dependencias compartidas por todos los tipos de comprobante."""

    resolver: EmpresaResolver
    empresas_repository: EmpresasRepository
    establecimientos_repository: EstablecimientosRepository
    puntos_emision_repository: PuntosEmisionRepository
    clave_acceso_generator: ClaveAccesoGenerator
    xml_generator: XMLGenerator
    xml_signer: XMLSigner
    sri_gateway: SRIComprobantesGateway
    file_storage: FileStorage
    mail_sender: MailSender
    archivos: DocumentoArchivos
    exporter: ReportExporter
    logger: ActivityLogger
    cola_rides: ColaRides = field(default_factory=ColaRidesNula)
    cifrador: CifradorClaves = field(default_factory=CifradorDeshabilitado)


def build_documento_services(
    spec: DocumentoSpec, repository: DocumentoEmitidoRepository, deps: EmisionDeps
) -> DocumentoServices:
    d = deps
    upsert = UpsertDocumentoUseCase(
        spec=spec, repository=repository, clave_acceso_generator=d.clave_acceso_generator,
        empresas_repository=d.empresas_repository,
    )
    receive = ReceiveDocumentosUseCase(
        spec=spec, resolver=d.resolver, establecimientos_repository=d.establecimientos_repository,
        puntos_emision_repository=d.puntos_emision_repository, upsert_use_case=upsert, logger=d.logger,
    )
    create_xml = CreateXMLDocumentosUseCase(
        spec=spec, resolver=d.resolver, repository=repository,
        establecimientos_repository=d.establecimientos_repository, xml_generator=d.xml_generator,
        xml_signer=d.xml_signer, file_storage=d.file_storage, logger=d.logger, cifrador=d.cifrador,
    )
    send_sri = SendDocumentosSRIUseCase(
        spec=spec, resolver=d.resolver, repository=repository, sri_gateway=d.sri_gateway,
        file_storage=d.file_storage, logger=d.logger,
    )
    authorize = AuthorizeDocumentosSRIUseCase(
        spec=spec, resolver=d.resolver, repository=repository, sri_gateway=d.sri_gateway,
        file_storage=d.file_storage, logger=d.logger,
    )
    send_email = SendEmailDocumentosUseCase(
        spec=spec, resolver=d.resolver, repository=repository, archivos=d.archivos,
        mail_sender=d.mail_sender, logger=d.logger, cola_rides=d.cola_rides,
    )
    consultar = ConsultarEmitidasUseCase(spec=spec, resolver=d.resolver, repository=repository)
    return DocumentoServices(
        spec=spec,
        repository=repository,
        receive=receive,
        create_xml=create_xml,
        send_sri=send_sri,
        authorize=authorize,
        send_email=send_email,
        consultar=consultar,
        consolidar=ConsolidarDocumentoUseCase(spec=spec, resolver=d.resolver, repository=repository, logger=d.logger),
        anular=AnularDocumentoUseCase(spec=spec, resolver=d.resolver, repository=repository, logger=d.logger),
        listar=ListEmitidosUseCase(resolver=d.resolver, repository=repository),
        exportar=ExportEmitidosUseCase(spec=spec, resolver=d.resolver, repository=repository, exporter=d.exporter),
        archivo=GetDocumentoArchivoUseCase(spec=spec, resolver=d.resolver, repository=repository, archivos=d.archivos),
        emitir=EmitirDocumentosUseCase(
            spec=spec, receive=receive, receive_input=ReceiveDocumentosInput, create_xml=create_xml,
            send_sri=send_sri, authorize=authorize, send_email=send_email, consultar=consultar, logger=d.logger,
        ),
        upsert=upsert,
        avanzar=AvanzarDocumentoUseCase(
            spec=spec, resolver=d.resolver, repository=repository, create_xml=create_xml, send_sri=send_sri,
            authorize=authorize, send_email=send_email,
        ),
    )
