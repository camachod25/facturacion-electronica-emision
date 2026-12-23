from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.application.catalogos.ports.catalogos_repository import CatalogosRepository
from src.application.catalogos.use_cases.create_catalogos import CreateCatalogosUseCase
from src.application.catalogos.use_cases.delete_catalogos import DeleteCatalogosUseCase
from src.application.catalogos.use_cases.get_catalogos import GetCatalogosUseCase
from src.application.catalogos.use_cases.list_catalogos import ListCatalogosUseCase
from src.application.emision.ports.consulta_documentos_emitidos import ConsultaDocumentosEmitidos
from src.application.emision.services.documento_archivos import DocumentoArchivos
from src.application.emision.services.documento_services import DocumentoServices
from src.application.emision.services.empresa_resolver import EmpresaResolver
from src.application.emision.services.ride_builder import RideBuilder
from src.application.emision.specs import FACTURA, GUIA_REMISION, LIQUIDACION, NOTA_CREDITO, NOTA_DEBITO, RETENCION
from src.application.emision.use_cases.factura.get_factura import GetFacturaUseCase
from src.application.emision.use_cases.reprocesar_pendientes import ReprocesarPendientesEmpresaUseCase
from src.application.empresas.ports.empresas_repository import EmpresasRepository
from src.application.empresas.ports.cifrador_claves import CifradorClaves, CifradorDeshabilitado
from src.application.empresas.use_cases.delete_empresas import DeleteEmpresasUseCase
from src.application.empresas.use_cases.eliminar_clave_firma import EliminarClaveFirmaUseCase
from src.application.empresas.use_cases.get_empresa import GetEmpresaUseCase
from src.application.empresas.use_cases.list_empresas import ListEmpresasUseCase
from src.application.empresas.use_cases.subir_firma import SubirFirmaEmpresaUseCase
from src.application.empresas.use_cases.subir_logo import SubirLogoEmpresaUseCase
from src.application.empresas.use_cases.upsert_empresa import UpsertEmpresaUseCase
from src.application.establecimientos.ports.establecimientos_repository import EstablecimientosRepository
from src.application.establecimientos.use_cases.delete_establecimientos import DeleteEstablecimientosUseCase
from src.application.establecimientos.use_cases.get_establecimiento import GetEstablecimientoUseCase
from src.application.establecimientos.use_cases.list_establecimientos import ListEstablecimientosUseCase
from src.application.establecimientos.use_cases.upsert_establecimiento import UpsertEstablecimientoUseCase
from src.application.files.ports.barcode_creator import BarcodeCreator
from src.application.files.ports.file_storage import FileStorage
from src.application.files.ports.pdf_renderer import PDFRenderer
from src.application.logs.ports.activity_logger import ActivityLogger
from src.application.logs.ports.logs_repository import LogsRepository
from src.application.logs.use_cases.list_logs import DocumentoTimelineUseCase, ListLogsUseCase
from src.application.logs.use_cases.purge_logs import PurgeLogsUseCase
from src.application.mail.ports.mail_sender import MailSender
from src.application.puntos_emision.ports.puntos_emision_repository import PuntosEmisionRepository
from src.application.puntos_emision.use_cases.delete_puntos_emision import DeletePuntosEmisionUseCase
from src.application.puntos_emision.use_cases.get_punto_emision import GetPuntoEmisionUseCase
from src.application.puntos_emision.use_cases.list_puntos_emision import ListPuntosEmisionUseCase
from src.application.puntos_emision.use_cases.upsert_punto_emision import UpsertPuntoEmisionUseCase
from src.application.rides.ports.cola_rides import ColaRides, ColaRidesNula
from src.application.rides.use_cases.generar_rides_historicos import GenerarRidesHistoricosUseCase
from src.composition.config import get_config
from src.composition.emision_factory import EmisionDeps, build_documento_services
from src.domain.errors.domain_errors import DomainValidationError
from src.infrastructure.adapters.generators.etree_xml import EtreeXMLGenerator
from src.infrastructure.adapters.generators.sri_clave_acceso import SRIClaveAcceso
from src.infrastructure.adapters.logging.db_activity_logger import DbActivityLogger
from src.infrastructure.adapters.mail.smtp_mail import SMTPConnectionConfig, SMTPMail
from src.infrastructure.adapters.pdf.jinja_renderer import JinjaPDFRenderer
from src.infrastructure.adapters.pdf.python_barcode_creator import PythonBarcodeCreator
from src.infrastructure.adapters.pdf.xml_to_context_mapper import XMLToContextMapper
from src.infrastructure.adapters.reports.openpyxl_exporter import OpenpyxlReportExporter
from src.infrastructure.adapters.signers.xmlsec_xades_signer import XmlsecXadesBesSigner
from src.infrastructure.adapters.sri.requests_sri_comprobantes import RequestsSRIComprobantesGateway
from src.infrastructure.adapters.cifrado.fernet_cifrador import FernetCifradorClaves
from src.infrastructure.adapters.storage.alfresco_storage import AlfrescoFileStorage, AlfrescoStorageConfig
from src.infrastructure.adapters.storage.gcs_storage import GCSFileStorage, GCSStorageConfig
from src.infrastructure.adapters.storage.local_storage import LocalFileStorage
from src.infrastructure.errors.infrastructure_errors import InfrastructureError
from src.infrastructure.persistence.db.pg_consulta_documentos_emitidos import PgConsultaDocumentosEmitidos
from src.infrastructure.persistence.db.pg_emision_repository import PgEmisionRepository
from src.infrastructure.persistence.db.pg_guia_remision_repository import PgGuiaRemisionRepository
from src.infrastructure.persistence.db.pg_liquidacion_repository import PgLiquidacionRepository
from src.infrastructure.persistence.db.pg_logs_repository import PgLogsRepository
from src.infrastructure.persistence.db.pg_nota_credito_repository import PgNotaCreditoRepository
from src.infrastructure.persistence.db.pg_nota_debito_repository import PgNotaDebitoRepository
from src.infrastructure.persistence.db.pg_repository import (
    PgCatalogosRepository,
    PgConnectionConfig,
    PgEmpresasRepository,
    PgEstablecimientosRepository,
    PgPuntosEmisionRepository,
)
from src.infrastructure.persistence.db.pg_retencion_repository import PgRetencionRepository
from src.infrastructure.persistence.db.pg_xmls_para_ride_repository import PgXmlsParaRideRepository
from src.infrastructure.persistence.in_memory.in_memory_emision_repository import (
    InMemoryConsultaDocumentosEmitidos,
    InMemoryDocumentoRepository,
    InMemoryEmisionRepository,
    InMemoryGuiaRemisionRepository,
    InMemoryLiquidacionRepository,
    InMemoryNotaDebitoRepository,
    InMemoryRetencionRepository,
)
from src.infrastructure.persistence.in_memory.in_memory_logs_repository import InMemoryLogsRepository
from src.infrastructure.persistence.in_memory.in_memory_repository import (
    InMemoryCatalogosRepository,
    InMemoryEmpresasRepository,
    InMemoryEstablecimientosRepository,
    InMemoryPuntosEmisionRepository,
)
from src.infrastructure.persistence.in_memory.in_memory_xmls_para_ride_repository import InMemoryXmlsParaRideRepository
from src.infrastructure.tasks.celery_cola_rides import CeleryColaRides


@dataclass
class Container:
    """Composition root de la emision de comprobantes electronicos y su configuracion."""

    # Catalogos del SRI
    catalogos_repository: CatalogosRepository
    create_catalogos_use_case: CreateCatalogosUseCase
    get_catalogos_use_case: GetCatalogosUseCase
    list_catalogos_use_case: ListCatalogosUseCase
    delete_catalogos_use_case: DeleteCatalogosUseCase

    # Registro de actividad (logs en BD)
    logs_repository: LogsRepository
    activity_logger: ActivityLogger
    list_logs_use_case: ListLogsUseCase
    documento_timeline_use_case: DocumentoTimelineUseCase
    purge_logs_use_case: PurgeLogsUseCase

    # Emision (un conjunto de casos de uso por tipo de comprobante)
    empresa_resolver: EmpresaResolver
    emision: dict[str, DocumentoServices]
    reprocesar_pendientes_use_case: ReprocesarPendientesEmpresaUseCase
    get_factura_use_case: GetFacturaUseCase
    consulta_documentos_emitidos: ConsultaDocumentosEmitidos

    # Empresas emisoras
    empresas_repository: EmpresasRepository
    upsert_empresa_use_case: UpsertEmpresaUseCase
    list_empresas_use_case: ListEmpresasUseCase
    get_empresa_use_case: GetEmpresaUseCase
    delete_empresas_use_case: DeleteEmpresasUseCase
    subir_firma_empresa_use_case: SubirFirmaEmpresaUseCase
    eliminar_clave_firma_use_case: EliminarClaveFirmaUseCase
    cifrador_claves: CifradorClaves
    subir_logo_empresa_use_case: SubirLogoEmpresaUseCase

    # Establecimientos
    establecimientos_repository: EstablecimientosRepository
    upsert_establecimiento_use_case: UpsertEstablecimientoUseCase
    list_establecimientos_use_case: ListEstablecimientosUseCase
    get_establecimiento_use_case: GetEstablecimientoUseCase
    delete_establecimientos_use_case: DeleteEstablecimientosUseCase

    # Puntos de emision
    puntos_emision_repository: PuntosEmisionRepository
    upsert_punto_emision_use_case: UpsertPuntoEmisionUseCase
    list_puntos_emision_use_case: ListPuntosEmisionUseCase
    get_punto_emision_use_case: GetPuntoEmisionUseCase
    delete_puntos_emision_use_case: DeletePuntosEmisionUseCase

    # Archivos, PDF y correo
    file_storage: FileStorage
    pdf_renderer: PDFRenderer
    barcode_creator: BarcodeCreator
    mail_sender: MailSender

    # RIDE guardados en el storage y generados en segundo plano (cola `rides`)
    ride_builder: RideBuilder
    cola_rides: ColaRides
    generar_rides_historicos_use_case: GenerarRidesHistoricosUseCase

    @classmethod
    def build(cls) -> "Container":
        config = get_config()
        backend = config.persistence

        catalogos_repository = _build_pg_or_memory(backend, PgCatalogosRepository, InMemoryCatalogosRepository)
        empresas_repository = _build_pg_or_memory(backend, PgEmpresasRepository, InMemoryEmpresasRepository)
        if isinstance(empresas_repository, PgEmpresasRepository):
            empresas_repository.asegurar_esquema()  # bases creadas antes de empresas.firma_clave_cifrada
        establecimientos_repository = _build_pg_or_memory(
            backend, PgEstablecimientosRepository, InMemoryEstablecimientosRepository
        )
        puntos_emision_repository = _build_pg_or_memory(
            backend, PgPuntosEmisionRepository, InMemoryPuntosEmisionRepository
        )
        logs_repository = _build_pg_or_memory(backend, PgLogsRepository, InMemoryLogsRepository)
        activity_logger = DbActivityLogger(logs_repository, nivel_minimo=config.log_db_level)

        file_storage = _build_file_storage(config.file_storage)
        pdf_renderer = JinjaPDFRenderer(templates_dir=Path("templates"))
        barcode_creator = PythonBarcodeCreator()
        mail_sender = _build_mail_sender()

        empresa_resolver = EmpresaResolver(empresas_repository=empresas_repository)
        cifrador_claves: CifradorClaves = (
            FernetCifradorClaves(config.firma_clave_keys) if config.firma_clave_keys else CifradorDeshabilitado()
        )
        ride_builder = RideBuilder(
            file_storage=file_storage,
            pdf_renderer=pdf_renderer,
            xml_mapper=XMLToContextMapper(),
            barcode_creator=barcode_creator,
            catalogos_repository=catalogos_repository,
        )
        # En memoria (pruebas/desarrollo) no hay broker: los RIDE se generan en la primera descarga.
        cola_rides: ColaRides = ColaRidesNula() if backend == "in_memory" else CeleryColaRides()
        deps = EmisionDeps(
            resolver=empresa_resolver,
            empresas_repository=empresas_repository,
            establecimientos_repository=establecimientos_repository,
            puntos_emision_repository=puntos_emision_repository,
            clave_acceso_generator=SRIClaveAcceso(),
            xml_generator=EtreeXMLGenerator(ruc_proveedor=config.sri_ruc_proveedor),
            xml_signer=XmlsecXadesBesSigner(),
            sri_gateway=RequestsSRIComprobantesGateway(config.sri_test_url, config.sri_prod_url),
            file_storage=file_storage,
            mail_sender=mail_sender,
            archivos=DocumentoArchivos(
                file_storage=file_storage, ride_builder=ride_builder, empresas_repository=empresas_repository
            ),
            exporter=OpenpyxlReportExporter(),
            logger=activity_logger,
            cola_rides=cola_rides,
            cifrador=cifrador_claves,
        )

        facturas_repository = _build_pg_or_memory(backend, PgEmisionRepository, InMemoryEmisionRepository)
        notas_credito_repository = _build_pg_or_memory(backend, PgNotaCreditoRepository, InMemoryDocumentoRepository)
        notas_debito_repository = _build_pg_or_memory(backend, PgNotaDebitoRepository, InMemoryNotaDebitoRepository)
        liquidaciones_repository = _build_pg_or_memory(
            backend, PgLiquidacionRepository, InMemoryLiquidacionRepository
        )
        retenciones_repository = _build_pg_or_memory(backend, PgRetencionRepository, InMemoryRetencionRepository)
        guias_remision_repository = _build_pg_or_memory(
            backend, PgGuiaRemisionRepository, InMemoryGuiaRemisionRepository
        )
        consulta_documentos_emitidos = _build_consulta_documentos_emitidos(
            backend,
            (
                facturas_repository,
                notas_credito_repository,
                notas_debito_repository,
                liquidaciones_repository,
                retenciones_repository,
                guias_remision_repository,
            ),
        )
        emision = {
            "facturas": build_documento_services(FACTURA, facturas_repository, deps),
            "notas_credito": build_documento_services(NOTA_CREDITO, notas_credito_repository, deps),
            "notas_debito": build_documento_services(NOTA_DEBITO, notas_debito_repository, deps),
            "liquidaciones": build_documento_services(LIQUIDACION, liquidaciones_repository, deps),
            "retenciones": build_documento_services(RETENCION, retenciones_repository, deps),
            "guias_remision": build_documento_services(GUIA_REMISION, guias_remision_repository, deps),
        }

        return cls(
            catalogos_repository=catalogos_repository,
            create_catalogos_use_case=CreateCatalogosUseCase(repository=catalogos_repository),
            get_catalogos_use_case=GetCatalogosUseCase(repository=catalogos_repository),
            list_catalogos_use_case=ListCatalogosUseCase(repository=catalogos_repository),
            delete_catalogos_use_case=DeleteCatalogosUseCase(repository=catalogos_repository),
            logs_repository=logs_repository,
            activity_logger=activity_logger,
            list_logs_use_case=ListLogsUseCase(repository=logs_repository),
            documento_timeline_use_case=DocumentoTimelineUseCase(repository=logs_repository),
            purge_logs_use_case=PurgeLogsUseCase(repository=logs_repository, logger=activity_logger),
            empresa_resolver=empresa_resolver,
            emision=emision,
            reprocesar_pendientes_use_case=ReprocesarPendientesEmpresaUseCase(
                servicios=emision, logger=activity_logger
            ),
            get_factura_use_case=GetFacturaUseCase(
                repository=facturas_repository,
                file_storage=file_storage,
                ride_builder=ride_builder,
                empresas_repository=empresas_repository,
            ),
            consulta_documentos_emitidos=consulta_documentos_emitidos,
            empresas_repository=empresas_repository,
            upsert_empresa_use_case=UpsertEmpresaUseCase(repository=empresas_repository),
            list_empresas_use_case=ListEmpresasUseCase(repository=empresas_repository),
            get_empresa_use_case=GetEmpresaUseCase(repository=empresas_repository),
            delete_empresas_use_case=DeleteEmpresasUseCase(repository=empresas_repository),
            subir_firma_empresa_use_case=SubirFirmaEmpresaUseCase(
                repository=empresas_repository, file_storage=file_storage, logger=activity_logger,
                cifrador=cifrador_claves,
            ),
            eliminar_clave_firma_use_case=EliminarClaveFirmaUseCase(
                repository=empresas_repository, logger=activity_logger
            ),
            cifrador_claves=cifrador_claves,
            subir_logo_empresa_use_case=SubirLogoEmpresaUseCase(
                repository=empresas_repository, file_storage=file_storage, logger=activity_logger
            ),
            establecimientos_repository=establecimientos_repository,
            upsert_establecimiento_use_case=UpsertEstablecimientoUseCase(
                repository=establecimientos_repository,
                puntos=puntos_emision_repository,
                documentos=consulta_documentos_emitidos,
            ),
            list_establecimientos_use_case=ListEstablecimientosUseCase(repository=establecimientos_repository),
            get_establecimiento_use_case=GetEstablecimientoUseCase(repository=establecimientos_repository),
            delete_establecimientos_use_case=DeleteEstablecimientosUseCase(
                repository=establecimientos_repository,
                puntos=puntos_emision_repository,
                documentos=consulta_documentos_emitidos,
            ),
            puntos_emision_repository=puntos_emision_repository,
            upsert_punto_emision_use_case=UpsertPuntoEmisionUseCase(
                repository=puntos_emision_repository,
                establecimientos=establecimientos_repository,
                documentos=consulta_documentos_emitidos,
            ),
            list_puntos_emision_use_case=ListPuntosEmisionUseCase(repository=puntos_emision_repository),
            get_punto_emision_use_case=GetPuntoEmisionUseCase(repository=puntos_emision_repository),
            delete_puntos_emision_use_case=DeletePuntosEmisionUseCase(
                repository=puntos_emision_repository,
                establecimientos=establecimientos_repository,
                documentos=consulta_documentos_emitidos,
            ),
            file_storage=file_storage,
            pdf_renderer=pdf_renderer,
            barcode_creator=barcode_creator,
            mail_sender=mail_sender,
            ride_builder=ride_builder,
            cola_rides=cola_rides,
            generar_rides_historicos_use_case=GenerarRidesHistoricosUseCase(
                xmls=_build_pg_or_memory(backend, PgXmlsParaRideRepository, InMemoryXmlsParaRideRepository),
                ride_builder=ride_builder,
            ),
        )


def _build_pg_or_memory(backend: str, pg_cls, in_memory_cls):
    """Instancia el repositorio Postgres o el in-memory segun el backend de persistencia."""
    config = get_config()

    if backend == "in_memory":
        return in_memory_cls()

    if backend in {"postgres", "postgresql", "pg"}:
        if not all([config.db_host, config.db_port, config.db_name, config.db_user, config.db_password]):
            raise DomainValidationError(
                "Faltan variables de conexion DB en .env (DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD)."
            )
        return pg_cls(
            config=PgConnectionConfig(
                host=config.db_host,
                port=config.db_port,
                dbname=config.db_name,
                user=config.db_user,
                password=config.db_password,
            )
        )

    raise ValueError("PERSISTENCE invalido. Usa 'in_memory' o 'postgres'.")


def _build_consulta_documentos_emitidos(backend: str, repositorios: tuple) -> ConsultaDocumentosEmitidos:
    """En memoria consulta los mismos repositorios que usa la emision; en Postgres, las tablas cab_*."""
    if backend == "in_memory":
        return InMemoryConsultaDocumentosEmitidos(repositorios=repositorios)
    return _build_pg_or_memory(backend, PgConsultaDocumentosEmitidos, InMemoryConsultaDocumentosEmitidos)


def _build_file_storage(file_system: str | None) -> FileStorage:
    config = get_config()

    if file_system == "local":
        return LocalFileStorage(base_dir=config.fs_path)

    if file_system == "gcs":
        if not all([config.file_storage, config.fs_credentials]):
            raise DomainValidationError("Faltan variables del File Storage.")
        return GCSFileStorage(
            config=GCSStorageConfig(
                bucket_name=config.fs_bucket,
                credentials_path=config.fs_credentials,
            )
        )

    if file_system == "alfresco":
        variables = {
            "ALFRESCO_URL": config.alfresco_url,
            "ALFRESCO_USER": config.alfresco_user,
            "ALFRESCO_PASSWORD": config.alfresco_password,
            "ALFRESCO_ROOT_NODE": config.alfresco_root_node,
        }
        faltantes = [nombre for nombre, valor in variables.items() if not valor]
        if faltantes:
            raise DomainValidationError(f"Faltan variables de Alfresco: {', '.join(faltantes)}")
        return AlfrescoFileStorage(
            AlfrescoStorageConfig(
                url=config.alfresco_url,
                user=config.alfresco_user,
                password=config.alfresco_password,
                root_node=config.alfresco_root_node,
                timeout=config.alfresco_timeout,
            )
        )

    raise ValueError("FILE_STORAGE invalido. Usa 'local', 'gcs' o 'alfresco'.")


class _UnavailableMailSender(MailSender):
    def send_mail(self, mail, template: str, logo: str, context: dict | None = None) -> None:
        raise InfrastructureError(
            "Servicio de correo no configurado. Defina MAIL_SERVER, MAIL_USERNAME, MAIL_PASSWORD y MAIL_PORT."
        )


def _build_mail_sender() -> MailSender:
    config = get_config()

    if not all([config.mail_server, config.mail_username, config.mail_password, config.mail_port]):
        return _UnavailableMailSender()

    return SMTPMail(
        config=SMTPConnectionConfig(
            mail_server=config.mail_server,
            mail_username=config.mail_username,
            mail_password=config.mail_password,
            mail_port=int(config.mail_port),
        ),
        template_path=Path("templates"),
        logo_path=Path("media/logos"),
    )


container = Container.build()
