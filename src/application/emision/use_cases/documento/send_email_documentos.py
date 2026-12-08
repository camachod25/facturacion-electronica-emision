from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from src.application.emision.dtos.factura.batch_dto import BatchOutput, EmpresaScope
from src.application.emision.ports.documento_repository import DocumentoEmitidoRepository
from src.application.emision.services.documento_archivos import DocumentoArchivos
from src.application.emision.services.empresa_resolver import EmpresaResolver
from src.application.emision.specs import DocumentoSpec
from src.application.logs.ports.activity_logger import ActivityLogger, NullActivityLogger
from src.application.mail.ports.mail_sender import MailSender
from src.application.rides.ports.cola_rides import ColaRides, ColaRidesNula
from src.domain.errors.domain_errors import EntityNotFoundError
from src.domain.files.entities.file import File
from src.domain.mail.entities.mail import DestinatarioCorreo, Mail
from src.domain.mail.value_objects.contacto import CorreoElectronico
from src.domain.mail.value_objects.contenido import AsuntoCorreo, CuerpoCorreo
from src.shared.result import Result


def _destinos_de(para: str | Sequence[str] | None) -> list[str]:
    if not para:
        return []
    return [para] if isinstance(para, str) else [d for d in para if d]


@dataclass
class SendEmailDocumentosUseCase:
    """Envia por correo XML y RIDE de documentos AUTORIZADO.

    Al armar el correo, el RIDE queda guardado en el storage. Los documentos sin correo del receptor no se envian, pero
    su RIDE se pide en segundo plano para que tambien quede guardado.

    Con `clave_acceso` envia ese documento; sin ella, los autorizados pendientes de consolidar ('P') que aun no se enviaron por correo.
    `requerir_documentos=False` (usado por el flujo de emision) no falla cuando no hay nada que enviar.
    """

    spec: DocumentoSpec
    resolver: EmpresaResolver
    repository: DocumentoEmitidoRepository
    archivos: DocumentoArchivos
    mail_sender: MailSender
    logger: ActivityLogger = field(default_factory=NullActivityLogger)
    cola_rides: ColaRides = field(default_factory=ColaRidesNula)

    def execute(
        self,
        scope: EmpresaScope,
        clave_acceso: str | None = None,
        para: str | Sequence[str] | None = None,
        requerir_documentos: bool = True,
    ) -> Result[BatchOutput]:
        s = self.spec
        try:
            empresa = self.resolver.resolver_empresa(scope.ruc)
            if clave_acceso:
                documentos = self.repository.listar_por_estado(
                    empresa.id, estados=("AUTORIZADO",), clave_acceso=clave_acceso
                )
            else:
                documentos = self.repository.listar_por_estado(
                    empresa.id, estados=("AUTORIZADO",), estado_consolidacion="P", correo_pendiente=True
                )

            if not documentos:
                if requerir_documentos:
                    raise EntityNotFoundError(s.singular.capitalize(), clave_acceso)
                return Result.ok(BatchOutput(message=f"no hay {s.plural} autorizadas por enviar"))

            enviadas = 0
            errores: list[dict] = []
            for doc in documentos:
                clave = doc.clave_acceso.valor
                try:
                    destinos = _destinos_de(para) or [s.receptor_correo(doc)]
                    if not destinos[0]:
                        # Sin correo del receptor no hay a quien enviar: se omite sin error ni marca, pero el RIDE
                        # se genera en segundo plano para que la descarga no tenga que armarlo.
                        if doc.xml_autorizado:
                            self.cola_rides.encolar(doc.xml_autorizado, empresa.logo.valor, clave)
                        continue
                    xml = self.archivos.xml_autorizado(doc).b64
                    ride = self.archivos.ride(doc)
                    mail = Mail(
                        asunto=AsuntoCorreo(f"{s.etiqueta} - {clave}"),
                        cuerpo=CuerpoCorreo(f"{s.etiqueta.capitalize()} {clave} adjunta."),
                        destinatarios=[DestinatarioCorreo(correo=CorreoElectronico(d)) for d in destinos],
                        adjuntos=[
                            File(ruta=f"{clave}.xml", nombre=f"{clave}.xml", mime_type="application/xml", b64=xml),
                            File(ruta=f"{clave}.pdf", nombre=f"{clave}.pdf", mime_type="application/pdf", b64=ride),
                        ],
                    )
                    self.mail_sender.send_mail(
                        mail=mail,
                        template="template-mail.html",
                        logo="logo.png",
                        context={
                            "to": s.receptor_nombre(doc),
                            "doc": s.etiqueta,
                            "article": "la cual se encuentra adjunta",
                            "from": str(empresa.razon_social),
                        },
                    )
                    self.repository.marcar_correo_enviado(doc)
                    enviadas += 1
                    self.logger.info(
                        f"{s.codigo}.correo.enviado", f"Correo enviado a {', '.join(destinos)}", modulo=s.codigo,
                        clave_acceso=clave, id_empresa=empresa.id, contexto={"destinatario": ", ".join(destinos)},
                    )
                except Exception as exc:
                    self.logger.error(
                        f"{s.codigo}.correo.error", f"Error al enviar el correo: {exc}", modulo=s.codigo,
                        clave_acceso=clave, id_empresa=empresa.id, exc=exc,
                    )
                    errores.append({"documento": doc.pk_cliente, "error": f"Error al enviar {s.singular} {clave}: {exc}"})

            return Result.ok(BatchOutput(message=f"email enviado con {s.singular}", processed=enviadas, errors=errores))
        except Exception as exc:
            return Result.from_exception(exc)
