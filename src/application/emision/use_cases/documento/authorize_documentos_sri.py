from __future__ import annotations

import base64
from dataclasses import dataclass, field
from datetime import datetime

from src.application.emision.dtos.factura.batch_dto import BatchOutput, EmpresaScope
from src.application.emision.ports.documento_repository import DocumentoEmitidoRepository
from src.application.emision.ports.sri_comprobantes_gateway import SRIComprobantesGateway
from src.application.emision.services.empresa_resolver import EmpresaResolver
from src.application.emision.specs import DocumentoSpec
from src.application.files.ports.file_storage import FileStorage
from src.application.logs.ports.activity_logger import ActivityLogger, NullActivityLogger
from src.domain.emision.value_objects.contacto import EstadoSri
from src.shared.result import Result


def _parse_fecha_autorizacion(valor: str | None) -> datetime | None:
    if not valor:
        return None
    # El SRI responde ISO-8601 con zona (2025-01-02T10:00:00-05:00): se guarda la hora local sin zona.
    return datetime.fromisoformat(valor).replace(tzinfo=None)


@dataclass
class AuthorizeDocumentosSRIUseCase:
    """Consulta la autorizacion de los documentos RECIBIDA/DEVUELTA y guarda el XML autorizado."""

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
                empresa.id, estados=("RECIBIDA", "DEVUELTA"), clave_acceso=clave_acceso
            )
            if not documentos:
                return Result.ok(BatchOutput(message=f"no hay {s.plural} pendientes de validacion en el SRI"))

            errores: list[dict] = []
            procesadas = 0
            for doc in documentos:
                clave = doc.clave_acceso.valor
                try:
                    resultado = self.sri_gateway.autorizar(clave, doc.ambiente.valor)
                    if resultado.estado == "AUTORIZADO" and resultado.xml_autorizado:
                        ruta = s.ruta_autorizadas.format(ruc=empresa.ruc, clave=clave)
                        self.file_storage.save_file(
                            b64=base64.b64encode(resultado.xml_autorizado.encode("utf-8")).decode("utf-8"),
                            ruta=ruta,
                            mime_type="application/xml",
                        )
                        doc.xml_autorizado = ruta
                    doc.estado_sri = EstadoSri(resultado.estado)
                    doc.fecha_autorizacion = _parse_fecha_autorizacion(resultado.fecha_autorizacion)
                    doc.mensaje_sri = resultado.mensaje
                    self.repository.actualizar_estado(doc)
                    procesadas += 1
                    autorizada = resultado.estado == "AUTORIZADO"
                    self.logger.log(
                        "info" if autorizada else "warning",
                        f"{s.codigo}.sri.autorizada" if autorizada else f"{s.codigo}.sri.no_autorizada",
                        f"SRI autorización: {resultado.estado}"
                        + (f" - {resultado.mensaje}" if resultado.mensaje and not autorizada else ""),
                        modulo=s.codigo, clave_acceso=clave, id_empresa=empresa.id,
                        contexto={"estado": resultado.estado, "mensaje_sri": resultado.mensaje,
                                  "fecha_autorizacion": resultado.fecha_autorizacion},
                    )
                except Exception as exc:
                    self.logger.error(
                        f"{s.codigo}.sri.autorizacion_error", f"Error al consultar la autorización: {exc}",
                        modulo=s.codigo, clave_acceso=clave, id_empresa=empresa.id, exc=exc,
                    )
                    errores.append({
                        "documento": doc.pk_cliente,
                        "error": f"Error al validar {s.singular} {doc.secuencial.valor} en el SRI: {exc}",
                    })

            self.logger.log(
                "warning" if errores else "info", f"{s.codigo}.sri.autorizacion_fin",
                f"Autorización: {procesadas} consultada(s), {len(errores)} con error", modulo=s.codigo,
                id_empresa=empresa.id, contexto={"procesadas": procesadas, "errores": len(errores)},
            )
            return Result.ok(BatchOutput(message=f"{s.plural} validadas en el SRI", processed=procesadas, errors=errores))
        except Exception as exc:
            self.logger.error(
                f"{s.codigo}.sri.autorizacion_fallo", f"No se pudo validar en el SRI: {exc}", modulo=s.codigo, exc=exc
            )
            return Result.from_exception(exc)
