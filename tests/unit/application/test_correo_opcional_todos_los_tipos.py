"""El correo del receptor es opcional en los seis comprobantes: se emite igual, el XML es valido y no se envia nada."""
from __future__ import annotations

import base64

import pytest

from src.application.emision.services.ride_builder import RideBuilder
from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveDocumentosInput
from src.application.mail.ports.mail_sender import MailSender
from tests.helpers.emision_fixtures import Emision
from tests.helpers.emision_tipos import TIPOS, TipoCaso, scope_de, validar_xsd

_FIRMA_VACIA = '<ds:Signature xmlns:ds="http://www.w3.org/2000/09/xmldsig#"/>'
SIN_FACTURA = [t for t in TIPOS if t.nombre != "factura"]  # la factura ya tiene sus pruebas propias
IDS = [t.nombre for t in SIN_FACTURA]


class MailFalso(MailSender):
    def __init__(self) -> None:
        self.enviados: list = []

    def send_mail(self, mail, template, logo, context=None) -> None:
        self.enviados.append(mail)


class RideFalso(RideBuilder):

    def build(self, xml_b64, logo, clave_acceso) -> str:
        return "UERG"


def _emitir(tipo: TipoCaso, **payload) -> tuple[Emision, str]:
    em = Emision(mail_sender=MailFalso(), ride_builder=RideFalso(file_storage=None, pdf_renderer=None), spec=tipo.spec, repo_cls=tipo.repo)
    r = em.receive.execute(ReceiveDocumentosInput(scope_de(em), [tipo.payload(**payload)]))
    assert r.value.processed == 1, r.value.errors
    return em, em.repo.listar_por_estado(em.id_empresa)[0].clave_acceso.valor


def _xml(em: Emision, clave: str) -> str:
    em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), "clave", clave_acceso=clave))
    doc = em.repo.obtener(clave_acceso=clave)
    return base64.b64decode(em.storage.files[doc.xml_enviado][0]).decode()


@pytest.mark.unit
@pytest.mark.parametrize("tipo", SIN_FACTURA, ids=IDS)
class TestSinCorreo:
    @pytest.mark.parametrize("correo", [None, "", "   "])
    def test_se_recibe_sin_correo_y_queda_sin_correo(self, tipo: TipoCaso, correo) -> None:
        em, clave = _emitir(tipo, **{tipo.campo_correo: correo})

        assert tipo.spec.receptor_correo(em.repo.obtener(clave_acceso=clave)) is None

    def test_la_clave_ausente_tambien_vale(self, tipo: TipoCaso) -> None:
        payload = tipo.payload()
        del payload[tipo.campo_correo]
        em = Emision(mail_sender=MailFalso(), ride_builder=RideFalso(file_storage=None, pdf_renderer=None), spec=tipo.spec, repo_cls=tipo.repo)

        r = em.receive.execute(ReceiveDocumentosInput(scope_de(em), [payload]))

        assert r.value.processed == 1, r.value.errors

    def test_con_correo_queda_igual_que_antes(self, tipo: TipoCaso) -> None:
        em, clave = _emitir(tipo)

        assert tipo.spec.receptor_correo(em.repo.obtener(clave_acceso=clave)) == tipo.payload()[tipo.campo_correo]

    def test_un_correo_mal_formado_sigue_siendo_invalido(self, tipo: TipoCaso) -> None:
        em = Emision(mail_sender=MailFalso(), ride_builder=RideFalso(file_storage=None, pdf_renderer=None), spec=tipo.spec, repo_cls=tipo.repo)

        r = em.receive.execute(ReceiveDocumentosInput(scope_de(em), [tipo.payload(**{tipo.campo_correo: "no-es-correo"})]))

        assert r.value.processed == 0 and r.value.errors

    def test_el_xml_sin_correo_no_trae_el_email_y_valida_contra_el_xsd(self, tipo: TipoCaso) -> None:
        em, clave = _emitir(tipo, **{tipo.campo_correo: None})

        xml = _xml(em, clave)

        assert 'nombre="Email"' not in xml
        validar_xsd(xml.replace(_FIRMA_VACIA, ""), tipo.xsd)

    def test_el_xml_con_correo_sigue_escribiendo_el_email(self, tipo: TipoCaso) -> None:
        em, clave = _emitir(tipo)

        assert 'nombre="Email"' in _xml(em, clave)

    def test_avanzar_sin_correo_termina_autorizado_sin_enviar_nada(self, tipo: TipoCaso) -> None:
        em, clave = _emitir(tipo, **{tipo.campo_correo: None})

        r = em.services.avanzar.execute(scope_de(em), clave, "clave")

        assert r.is_success and r.value.estado == "AUTORIZADO", r
        assert r.value.correo_enviado_a is None and "correo" in r.value.aviso_correo.lower()
        assert em.mail.enviados == []

    def test_avanzar_con_correo_sigue_enviando_uno(self, tipo: TipoCaso) -> None:
        em, clave = _emitir(tipo)

        r = em.services.avanzar.execute(scope_de(em), clave, "clave")

        assert r.value.estado == "AUTORIZADO" and len(em.mail.enviados) == 1
