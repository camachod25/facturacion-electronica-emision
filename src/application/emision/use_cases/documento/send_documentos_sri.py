from __future__ import annotations

from dataclasses import dataclass, field

from src.application.emision.dtos.factura.batch_dto import BatchOutput, EmpresaScope
from src.application.emision.ports.documento_repository import DocumentoEmitidoRepository
from src.application.emision.ports.sri_comprobantes_gateway import SRIComprobantesGateway
from src.application.emision.services.empresa_resolver import EmpresaResolver
from src.application.emision.specs import DocumentoSpec
from src.application.files.ports.file_storage import FileStorage
from src.application.logs.ports.activity_logger import ActivityLogger, NullActivityLogger
from src.domain.emision.value_objects.contacto import EstadoSri
from src.domain.errors.domain_errors import DomainValidationError
from src.shared.result import Result


@dataclass
class SendDocumentosSRIUseCase:
    """Envia a recepcion del SRI los documentos XML_GENERADO (quedan RECIBIDA o DEVUELTA)."""

    spec: DocumentoSpec
    resolver: EmpresaResolver
    repository: DocumentoEmitidoRepository
    sri_gateway: SRIComprobantesGateway
    file_storage: FileStorage
    logger: ActivityLogger = field(default_factory=NullActivityLogger)

    def execute(self, scope: EmpresaScope, clave_acceso: str | None = None) -> Result[BatchOutput]:
        s = self.spec
        try:
            empresa = self.resolver.resolver_empresa(scope.ruc)
            documentos = self.repository.listar_por_estado(
                empresa.id, estados=("XML_GENERADO",), clave_acceso=clave_acceso
            )
            if not documentos:
                return Result.ok(BatchOutput(message=f"no hay {s.plural} pendientes de enviar XML"))

            errores: list[dict] = []
            procesadas = 0
            for doc in documentos:
                clave = doc.clave_acceso.valor
                try:
                    archivo = self.file_storage.download_file(doc.xml_enviado) if doc.xml_enviado else None
                    if archivo is None or not archivo.b64:
                        raise DomainValidationError("No se encontró el XML firmado.")
                    resultado = self.sri_gateway.enviar(archivo.b64, doc.ambiente.valor)
                    doc.estado_sri = EstadoSri(resultado.estado)
                    doc.mensaje_sri = resultado.mensaje
                    self.repository.actualizar_estado(doc)
                    procesadas += 1
                    devuelta = resultado.estado == "DEVUELTA"
                    self.logger.log(
                        "warning" if devuelta else "info",
                        f"{s.codigo}.sri.devuelta" if devuelta else f"{s.codigo}.sri.enviada",
                        f"SRI recepción: {resultado.estado}" + (f" - {resultado.mensaje}" if resultado.mensaje else ""),
                        modulo=s.codigo, clave_acceso=clave, id_empresa=empresa.id,
                        contexto={"estado": resultado.estado, "mensaje_sri": resultado.mensaje, "ambiente": doc.ambiente.valor},
                    )
                except Exception as exc:
                    self.logger.error(
                        f"{s.codigo}.sri.envio_error", f"Error al enviar al SRI: {exc}", modulo=s.codigo,
                        clave_acceso=clave, id_empresa=empresa.id, exc=exc,
                    )
                    errores.append({
                        "documento": doc.pk_cliente,
                        "error": f"Error al enviar {s.singular} {doc.secuencial.valor} al SRI: {exc}",
                    })

            self.logger.log(
                "warning" if errores else "info", f"{s.codigo}.sri.envio_fin",
                f"Envío al SRI: {procesadas} ok, {len(errores)} con error", modulo=s.codigo, id_empresa=empresa.id,
                contexto={"procesadas": procesadas, "errores": len(errores)},
            )
            return Result.ok(BatchOutput(message=f"{s.plural} enviadas al SRI", processed=procesadas, errors=errores))
        except Exception as exc:
            self.logger.error(f"{s.codigo}.sri.envio_fallo", f"No se pudo enviar al SRI: {exc}", modulo=s.codigo, exc=exc)
            return Result.from_exception(exc)
