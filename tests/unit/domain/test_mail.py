import pytest

from src.domain.errors.domain_errors import DomainValidationError
from src.domain.files.entities.file import File
from src.domain.mail.entities.mail import DestinatarioCorreo, Mail
from src.domain.mail.value_objects.contacto import CorreoElectronico, NombreDestinatario
from src.domain.mail.value_objects.contenido import AsuntoCorreo, CuerpoCorreo


@pytest.mark.unit
def test_mail_valido():
    destinatario = DestinatarioCorreo(
        correo=CorreoElectronico("cliente@example.com"),
        nombre=NombreDestinatario("Cliente Demo"),
    )
    adjunto = File(
        ruta="comprobantes/factura.xml",
        nombre="factura.xml",
        mime_type="application/xml",
        b64="PHhtbD48L3htbD4=",
    )

    mail = Mail(
        asunto=AsuntoCorreo("Tu comprobante electronico"),
        cuerpo=CuerpoCorreo("Adjuntamos tu XML."),
        destinatarios=[destinatario],
        adjuntos=[adjunto],
    )

    assert mail.destinatarios[0].correo.valor == "cliente@example.com"
    assert mail.adjuntos[0].nombre == "factura.xml"


@pytest.mark.unit
def test_mail_requiere_destinatarios():
    with pytest.raises(DomainValidationError):
        Mail(
            asunto=AsuntoCorreo("Tu comprobante electronico"),
            cuerpo=CuerpoCorreo("Adjuntamos tu XML."),
            destinatarios=[],
        )


@pytest.mark.unit
def test_correo_electronico_invalido():
    with pytest.raises(DomainValidationError):
        CorreoElectronico("correo-invalido")
