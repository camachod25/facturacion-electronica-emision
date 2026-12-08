"""Una factura sin correo del comprador: XML valido, sin correo que enviar y emision completa."""
from __future__ import annotations

import base64

import pytest

from src.application.emision.services.ride_builder import RideBuilder
from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveDocumentosInput
from src.application.emision.specs import FACTURA
from src.application.mail.ports.mail_sender import MailSender
from tests.helpers.emision_fixtures import Emision, factura_payload
from tests.helpers.emision_tipos import TIPOS, scope_de, validar_xsd

XSD_FACTURA = next(t.xsd for t in TIPOS if t.spec is FACTURA)


class MailFalso(MailSender):
    def __init__(self) -> None:
        self.enviados: list = []

    def send_mail(self, mail, template, logo, context=None) -> None:
        self.enviados.append(mail)


class RideFalso(RideBuilder):

    def build(self, xml_b64, logo, clave_acceso) -> str:
        return "UERG"


def _emitir(correo, **payload) -> tuple[Emision, str]:
    em = Emision(mail_sender=MailFalso(), ride_builder=RideFalso(file_storage=None, pdf_renderer=None))
    r = em.receive.execute(ReceiveDocumentosInput(scope_de(em), [factura_payload(correo_comprador=correo, **payload)]))
    assert r.value.processed == 1, r.value.errors
    return em, em.repo.listar_por_estado(em.id_empresa)[0].clave_acceso.valor


def _xml_firmado(em: Emision, clave: str) -> str:
    em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), "clave", clave_acceso=clave))
    doc = em.repo.obtener(clave_acceso=clave)
    return base64.b64decode(em.storage.files[doc.xml_enviado][0]).decode()


@pytest.mark.unit
class TestXml:
    def test_sin_correo_el_xml_no_trae_el_campo_email_y_es_valido(self) -> None:
        em, clave = _emitir(None)

        xml = _xml_firmado(em, clave)

        assert 'nombre="Email"' not in xml and "Observacion" in xml
        validar_xsd(xml.replace('<ds:Signature xmlns:ds="http://www.w3.org/2000/09/xmldsig#"/>', ""), XSD_FACTURA)

    def test_sin_correo_ni_otros_campos_adicionales_no_se_escribe_un_bloque_vacio(self) -> None:
        em, clave = _emitir(None, info_adicional=[], telefono_comprador=None)

        xml = _xml_firmado(em, clave)

        assert "infoAdicional" not in xml
        validar_xsd(xml.replace('<ds:Signature xmlns:ds="http://www.w3.org/2000/09/xmldsig#"/>', ""), XSD_FACTURA)

    def test_con_correo_el_xml_sigue_escribiendo_el_email(self) -> None:
        em, clave = _emitir("maria@example.com")

        assert 'nombre="Email"' in _xml_firmado(em, clave)


@pytest.mark.unit
class TestCorreo:
    def _autorizada(self, correo) -> tuple[Emision, str]:
        em, clave = _emitir(correo)
        r = em.services.avanzar.execute(scope_de(em), clave, "clave")
        assert r.is_success and r.value.estado == "AUTORIZADO", r
        return em, clave

    def test_avanzar_una_factura_sin_correo_termina_autorizada_sin_enviar_nada(self) -> None:
        em, clave = _emitir(None)

        r = em.services.avanzar.execute(scope_de(em), clave, "clave")

        assert r.is_success and r.value.estado == "AUTORIZADO"
        assert r.value.correo_enviado_a is None and "correo" in r.value.aviso_correo.lower()
        assert em.mail.enviados == []

    def test_con_correo_sigue_enviando_uno(self) -> None:
        em, clave = self._autorizada("maria@example.com")

        assert len(em.mail.enviados) == 1

    def test_el_envio_masivo_omite_la_factura_sin_correo_sin_error_ni_marcarla(self) -> None:
        em, clave = _emitir(None)
        em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), "clave"))
        em.send_sri.execute(scope_de(em))
        em.authorize.execute(scope_de(em))

        r = em.services.send_email.execute(scope_de(em), clave_acceso=clave, requerir_documentos=False)

        assert r.is_success and r.value.processed == 0 and r.value.errors == []
        assert em.mail.enviados == []
        assert em.repo.listar_por_estado(em.id_empresa, estados=("AUTORIZADO",), correo_pendiente=True)

    def test_con_para_explicito_si_envia_aunque_el_documento_no_tenga_correo(self) -> None:
        em, clave = _emitir(None)
        em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), "clave"))
        em.send_sri.execute(scope_de(em))
        em.authorize.execute(scope_de(em))

        r = em.services.send_email.execute(scope_de(em), clave_acceso=clave, para="otro@example.com")

        assert r.value.processed == 1 and len(em.mail.enviados) == 1


@pytest.mark.unit
class TestVariosDestinatarios:
    def _autorizada(self) -> tuple[Emision, str]:
        em, clave = _emitir("maria@example.com")
        assert em.services.avanzar.execute(scope_de(em), clave, "clave").value.estado == "AUTORIZADO"
        em.mail.enviados.clear()
        return em, clave

    def test_para_acepta_una_lista_y_envia_un_solo_correo_a_todos(self) -> None:
        em, clave = self._autorizada()

        r = em.services.send_email.execute(scope_de(em), clave_acceso=clave, para=["a@x.com", "b@y.com"])

        assert r.value.processed == 1 and len(em.mail.enviados) == 1
        assert [d.correo.valor for d in em.mail.enviados[0].destinatarios] == ["a@x.com", "b@y.com"]

    def test_para_como_texto_sigue_funcionando(self) -> None:
        em, clave = self._autorizada()

        em.services.send_email.execute(scope_de(em), clave_acceso=clave, para="solo@x.com")

        assert [d.correo.valor for d in em.mail.enviados[0].destinatarios] == ["solo@x.com"]

    def test_una_lista_vacia_usa_el_correo_del_documento(self) -> None:
        em, clave = self._autorizada()

        em.services.send_email.execute(scope_de(em), clave_acceso=clave, para=[])

        assert [d.correo.valor for d in em.mail.enviados[0].destinatarios] == ["maria@example.com"]
