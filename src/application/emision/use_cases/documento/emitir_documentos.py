from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.application.emision.dtos.factura.batch_dto import EmpresaScope
from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.specs import DocumentoSpec
from src.application.emision.use_cases.documento.authorize_documentos_sri import AuthorizeDocumentosSRIUseCase
from src.application.emision.use_cases.documento.create_xml_documentos import CreateXMLDocumentosUseCase
from src.application.emision.use_cases.documento.manage_documentos import (
    ConsultarEmitidasOutput,
    ConsultarEmitidasUseCase,
)
from src.application.emision.use_cases.documento.send_documentos_sri import SendDocumentosSRIUseCase
from src.application.emision.use_cases.documento.send_email_documentos import SendEmailDocumentosUseCase
from src.application.logs.ports.activity_logger import ActivityLogger, NullActivityLogger
from src.shared.result import Result


@dataclass
class EmitirDocumentosUseCase:
    """Proceso completo de emision: recibir -> XML firmado -> SRI -> autorizar -> correo -> consultar.

    `receive` es el caso de uso de recepcion del tipo de documento: execute(input) donde input trae scope y la lista.
    """

    spec: DocumentoSpec
    receive: Any
    receive_input: Any  # clase del DTO de recepcion: receive_input(scope, documentos)
    create_xml: CreateXMLDocumentosUseCase
    send_sri: SendDocumentosSRIUseCase
    authorize: AuthorizeDocumentosSRIUseCase
    send_email: SendEmailDocumentosUseCase
    consultar: ConsultarEmitidasUseCase
    logger: ActivityLogger = field(default_factory=NullActivityLogger)

    def execute(
        self, scope: EmpresaScope, clave_firma: str | None, documentos: list[dict]
    ) -> Result[ConsultarEmitidasOutput]:
        s = self.spec
        try:
            self.logger.info(
                f"{s.codigo}.emision.inicio", f"Inicia la emisión de {len(documentos)} {s.singular}(s)",
                modulo=s.codigo, contexto={"ruc": scope.ruc, "cantidad": len(documentos)},
            )
            pasos = (
                (f"recibir {s.plural}", lambda: self.receive.execute(self.receive_input(scope, documentos))),
                (f"crear xml {s.plural}", lambda: self.create_xml.execute(CreateXMLFacturasInput(scope, clave_firma))),
                (f"enviar {s.plural} al sri", lambda: self.send_sri.execute(scope)),
                (f"validar {s.plural} en el sri", lambda: self.authorize.execute(scope)),
                (f"enviar las {s.plural} por correo", lambda: self.send_email.execute(scope, requerir_documentos=False)),
            )
            for nombre, paso in pasos:
                resultado = paso()
                if resultado.is_failure:
                    self.logger.error(
                        f"{s.codigo}.emision.paso_fallido",
                        f"La emisión se detuvo en '{nombre}': {resultado.error.message}",
                        modulo=s.codigo, contexto={"paso": nombre, "codigo": resultado.error.code},
                    )
                    return Result.fail(resultado.error)
            final = self.consultar.execute(scope)
            self.logger.info(f"{s.codigo}.emision.fin", "Emisión terminada", modulo=s.codigo, contexto={"ruc": scope.ruc})
            return final
        except Exception as exc:
            return Result.from_exception(exc)
