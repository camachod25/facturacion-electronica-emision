from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
from pathlib import Path
import os

import smtplib
import ssl
import mimetypes
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email.mime.image import MIMEImage
from email import encoders
from html import escape

from src.application.mail.ports.mail_sender import MailSender
from src.domain.mail.entities.mail import Mail
from src.infrastructure.errors.infrastructure_errors import InfrastructureTimeoutError, InfrastructureError

# claves del contexto de los correos de comprobantes (template-mail.html); se reemplazan sin escapar
_CLAVES_DE_DOCUMENTO = ("to", "doc", "article", "from")

@dataclass(frozen=True)
class SMTPConnectionConfig():
    mail_server: str
    mail_username: str
    mail_password: str
    mail_port: int

class SMTPMail(MailSender):
    """
    Apdapter para enviar mails mediante el servicio smtp server
    """

    def __init__(
        self, 
        config: SMTPConnectionConfig,
        template_path: str | Path,
        logo_path: str | Path
    ) -> None:
        self._config = config
        self._template_path = template_path
        self._logo_path = logo_path

    def _connect(self):
        context = ssl.create_default_context()
        server = smtplib.SMTP_SSL(host=self._config.mail_server, port=self._config.mail_port, context=context)
        server.login(user=self._config.mail_username, password=self._config.mail_password)
        return server

    @staticmethod
    def _get_template(template: str, context: dict) -> str:
        context = context or {}
        with open(template, 'r', encoding='utf-8') as f:
            html = f.read()

        html = html.replace("{{emitidoa}}", context.get("to", ""))
        html = html.replace("{{comprobante}}", context.get("doc", ""))
        html = html.replace("{{articulo}}", context.get("article", ""))
        html = html.replace("{{emisor}}", context.get("from", ""))
        # plantillas con otros campos: cada {{clave}} del contexto, escapada
        for clave, valor in context.items():
            if clave not in _CLAVES_DE_DOCUMENTO:
                html = html.replace("{{" + clave + "}}", escape(str(valor)))

        return html

    @staticmethod
    def _get_logo(logo: str):
        with open(logo, 'rb') as img:
            image = MIMEImage(img.read())
            image.add_header('Content-ID', '<logoimagen>')
            image.add_header('Content-Disposition', 'inline', filename='logo.png')
        return image

    @staticmethod
    def _set_attachments(attachments: list) -> list[MIMEBase | MIMEImage]:
        parts: list[MIMEBase | MIMEImage] = []

        for a in attachments:
            mime_type = a.mime_type or mimetypes.guess_type(a.nombre)[0] or "application/octet-stream"
            maintype, subtype = mime_type.split("/", 1)

            try:
                if a.b64 is not None:
                    payload = a.contenido_bytes()
                else:
                    payload = Path(a.ruta).read_bytes()
            except Exception as exc:
                raise InfrastructureError(
                    f"No se pudo leer el adjunto '{a.nombre}'."
                ) from exc

            if maintype == "image":
                part = MIMEImage(payload, _subtype=subtype)
            else:
                part = MIMEBase(maintype, subtype)
                part.set_payload(payload)
                encoders.encode_base64(part)

            part.add_header(
                "Content-Disposition",
                "attachment",
                filename=a.nombre,
            )
            parts.append(part)

        return parts

    def _build_message(self, mail: Mail, template: str, logo: str, context: dict):
        msg_root = MIMEMultipart('mixed')
        msg_root['From'] = self._config.mail_username

        to_list = mail.destinatarios if isinstance(mail.destinatarios, (list, tuple)) else [mail.destinatarios]
        to_addresses = [dest.correo.valor for dest in to_list]

        msg_root['To'] = ", ".join(to_addresses)
        msg_root['Subject'] = mail.asunto.valor

        msg_related = MIMEMultipart('related')
        msg_alt = MIMEMultipart('alternative')
        content = self._get_template(template=template, context=context)
        msg_alt.attach(MIMEText(content, 'html', 'utf-8'))
        msg_related.attach(msg_alt)

        if logo is not None:
            img_logo = self._get_logo(logo=logo)
            msg_related.attach(img_logo)
        
        attachments = self._set_attachments(mail.adjuntos)
        for a in attachments:
            msg_root.attach(a)

        msg_root.attach(msg_related)
        return msg_root
        
    def send_mail(
        self, 
        mail: Mail,
        template: str,
        logo: str,
        context: Optional[dict] = None
    ):
        server = None
        try:
            server = self._connect()
            template = os.path.join(self._template_path, template)
            logo = os.path.join(self._logo_path, logo)
            message = self._build_message(mail=mail, template=template, logo=logo, context=context)
            server.sendmail(from_addr=message['From'], to_addrs=message['To'], msg=message.as_string())
        except Exception as exc:
            raise InfrastructureError("Error al enviar el correo") from exc
        finally:
            if server is not None:
                server.quit()
