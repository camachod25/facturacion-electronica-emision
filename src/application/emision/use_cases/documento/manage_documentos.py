from __future__ import annotations

from dataclasses import dataclass, field

from src.application.emision.dtos.factura.batch_dto import EmpresaScope
from src.application.emision.ports.documento_repository import DocumentoEmitidoRepository
from src.application.emision.services.empresa_resolver import EmpresaResolver
from src.application.emision.specs import DocumentoSpec
from src.application.logs.ports.activity_logger import ActivityLogger, NullActivityLogger
from src.domain.emision.value_objects.contacto import EstadoSri
from src.domain.errors.domain_errors import DomainValidationError, EntityNotFoundError
from src.shared.result import Result

ESTADO_CONSOLIDADA = "C"
ESTADO_PENDIENTE_CONSOLIDACION = "P"
ESTADO_ANULADO = "ANULADO"


@dataclass(frozen=True)
class DocumentoEmitidoItem:
    clave_acceso: str
    pk_cliente: str | None
    estado_sri: str


@dataclass(frozen=True)
class ConsultarEmitidasOutput:
    message: str
    facturas: list[DocumentoEmitidoItem]  # nombre historico del campo (API de facturas)


@dataclass(frozen=True)
class DocumentoEstadoOutput:
    clave_acceso: str
    message: str


def _clave(clave_acceso: str | None) -> str:
    if not clave_acceso:
        raise DomainValidationError("clave_acceso es obligatorio")
    return clave_acceso


@dataclass
class ConsolidarDocumentoUseCase:
    """Marca el documento como consolidado ('C'): el cliente ya lo descargo."""

    spec: DocumentoSpec
    resolver: EmpresaResolver
    repository: DocumentoEmitidoRepository
    logger: ActivityLogger = field(default_factory=NullActivityLogger)

    def execute(self, scope: EmpresaScope, clave_acceso: str | None) -> Result[DocumentoEstadoOutput]:
        s = self.spec
        try:
            clave = _clave(clave_acceso)
            empresa = self.resolver.resolver_empresa(scope.ruc)
            doc = self.repository.obtener(clave_acceso=clave, empresas=(empresa.id,))
            if doc is None:
                raise EntityNotFoundError(s.singular.capitalize(), clave)
            doc.estado_consolidacion = ESTADO_CONSOLIDADA
            self.repository.actualizar_estado(doc)
            self.logger.info(
                f"{s.codigo}.consolidada", f"{s.singular.capitalize()} consolidada", modulo=s.codigo,
                clave_acceso=clave, id_empresa=empresa.id,
            )
            return Result.ok(DocumentoEstadoOutput(clave, f"{s.singular} {clave} consolidada con éxito"))
        except Exception as exc:
            return Result.from_exception(exc)


@dataclass
class AnularDocumentoUseCase:
    """Marca el documento como ANULADO en el sistema (no gestiona la anulacion ante el SRI)."""

    spec: DocumentoSpec
    resolver: EmpresaResolver
    repository: DocumentoEmitidoRepository
    logger: ActivityLogger = field(default_factory=NullActivityLogger)

    def execute(self, scope: EmpresaScope, clave_acceso: str | None) -> Result[DocumentoEstadoOutput]:
        s = self.spec
        try:
            clave = _clave(clave_acceso)
            empresa = self.resolver.resolver_empresa(scope.ruc)
            doc = self.repository.obtener(clave_acceso=clave, empresas=(empresa.id,))
            if doc is None:
                raise EntityNotFoundError(s.singular.capitalize(), clave)
            anterior = doc.estado_sri.valor
            doc.estado_sri = EstadoSri(ESTADO_ANULADO)
            self.repository.actualizar_estado(doc)
            self.logger.warning(
                f"{s.codigo}.anulada", f"{s.singular.capitalize()} anulada (estado anterior: {anterior})",
                modulo=s.codigo, clave_acceso=clave, id_empresa=empresa.id, contexto={"estado_anterior": anterior},
            )
            return Result.ok(DocumentoEstadoOutput(clave, f"{s.singular} {clave} anulada con éxito."))
        except Exception as exc:
            return Result.from_exception(exc)


@dataclass
class ConsultarEmitidasUseCase:
    """Documentos pendientes de consolidar ('P') con su estado actual en el SRI."""

    spec: DocumentoSpec
    resolver: EmpresaResolver
    repository: DocumentoEmitidoRepository

    def execute(self, scope: EmpresaScope) -> Result[ConsultarEmitidasOutput]:
        try:
            empresa = self.resolver.resolver_empresa(scope.ruc)
            docs = self.repository.listar_por_estado(empresa.id, estado_consolidacion=ESTADO_PENDIENTE_CONSOLIDACION)
            if not docs:
                return Result.ok(ConsultarEmitidasOutput(f"no hay {self.spec.plural} pendientes de consolidacion", []))
            return Result.ok(
                ConsultarEmitidasOutput(
                    f"{self.spec.plural} consolidadas",
                    [DocumentoEmitidoItem(d.clave_acceso.valor, d.pk_cliente, d.estado_sri.valor) for d in docs],
                )
            )
        except Exception as exc:
            return Result.from_exception(exc)
