from __future__ import annotations

import base64
from pathlib import Path

import pytest

from src.domain.files.entities.file import File
from src.domain.mail.entities.mail import DestinatarioCorreo, Mail
from src.domain.mail.value_objects.contacto import CorreoElectronico, NombreDestinatario
from src.domain.mail.value_objects.contenido import AsuntoCorreo, CuerpoCorreo
from src.infrastructure.adapters.mail.smtp_mail import SMTPConnectionConfig, SMTPMail


class _FakeServer:
    def __init__(self) -> None:
        self.sent_messages: list[tuple[str, str, str]] = []

    def login(self, user: str, password: str) -> None:
        return None

    def sendmail(self, from_addr: str, to_addrs: str, msg: str) -> None:
        self.sent_messages.append((from_addr, to_addrs, msg))

    def quit(self) -> None:
        return None


def _build_mail() -> Mail:
    return Mail(
        asunto=AsuntoCorreo("Comprobante"),
        cuerpo=CuerpoCorreo("Adjunto comprobante"),
        destinatarios=[
            DestinatarioCorreo(
                correo=CorreoElectronico("cliente@example.com"),
                nombre=NombreDestinatario("Cliente Demo"),
            )
        ],
        adjuntos=[
            File(
                ruta="comprobantes/factura.xml",
                nombre="factura.xml",
                mime_type="application/xml",
                b64=base64.b64encode(b"<xml>ok</xml>").decode("utf-8"),
            )
        ],
    )


@pytest.mark.unit
def test_smtp_mail_build_message_y_envio(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    template_dir = tmp_path / "templates"
    logo_dir = tmp_path / "logos"
    template_dir.mkdir()
    logo_dir.mkdir()

    (template_dir / "template-mail.html").write_text(
        "<html>{{emitidoa}} {{comprobante}} {{articulo}} {{emisor}}</html>",
        encoding="utf-8",
    )
    (logo_dir / "logo.png").write_bytes(
        base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+XG7sAAAAASUVORK5CYII="
        )
    )

    fake_server = _FakeServer()

    mailer = SMTPMail(
        config=SMTPConnectionConfig(
            mail_server="smtp.example.com",
            mail_username="noreply@example.com",
            mail_password="secret",
            mail_port=465,
        ),
        template_path=template_dir,
        logo_path=logo_dir,
    )
    monkeypatch.setattr(mailer, "_connect", lambda: fake_server)

    mailer.send_mail(
        mail=_build_mail(),
        template="template-mail.html",
        logo="logo.png",
        context={"to": "Cliente Demo", "doc": "Factura", "article": "la", "from": "Empresa Demo"},
    )

    assert len(fake_server.sent_messages) == 1
    sent = fake_server.sent_messages[0]
    assert sent[0] == "noreply@example.com"
    assert "cliente@example.com" in sent[1]
    assert "Subject: Comprobante" in sent[2]
    assert "factura.xml" in sent[2]


@pytest.mark.unit
def test_smtp_mail_set_attachments_desde_b64() -> None:
    adjunto = File(
        ruta="comprobantes/factura.xml",
        nombre="factura.xml",
        mime_type="application/xml",
        b64=base64.b64encode(b"<xml>ok</xml>").decode("utf-8"),
    )

    parts = SMTPMail._set_attachments([adjunto])
    assert len(parts) == 1
    assert parts[0].get_filename() == "factura.xml"
