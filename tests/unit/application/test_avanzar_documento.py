"""Avance de un solo documento por su clave de acceso: lo que usa el portal de emision."""
from __future__ import annotations

import pytest

from src.application.emision.services.ride_builder import RideBuilder
from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveDocumentosInput
from src.application.emision.ports.sri_comprobantes_gateway import AutorizacionResult, RecepcionResult
from src.application.mail.ports.mail_sender import MailSender
from src.domain.emision.value_objects.contacto import EstadoSri
from tests.helpers.emision_fixtures import Emision, factura_payload
from tests.helpers.emision_tipos import scope_de


class MailFalso(MailSender):
    def __init__(self) -> None:
        self.enviados: list = []

    def send_mail(self, mail, template, logo, context=None) -> None:
        self.enviados.append(mail)


class RideFalso(RideBuilder):
    """Un RIDE de mentira para no renderizar PDF en estas pruebas."""


    def build(self, xml_b64, logo, clave_acceso) -> str:
        return "UERG"


def _em() -> Emision:
    em = Emision(mail_sender=MailFalso(), ride_builder=RideFalso(file_storage=None, pdf_renderer=None))
    em.mail_falso = em.mail
    return em


def _recibir(em: Emision, secuencial: str = "000000015") -> str:
    r = em.receive.execute(ReceiveDocumentosInput(
        scope_de(em), [factura_payload(secuencial=secuencial, pk_cliente=f"PK-{secuencial}")]))
    assert r.value.processed == 1, r.value.errors
    return next(d.clave_acceso.valor for d in em.repo.listar_por_estado(em.id_empresa) if d.secuencial.valor == secuencial)


def _estado(em: Emision, clave: str) -> str:
    return em.repo.obtener(clave_acceso=clave).estado_sri.valor


def _avanzar(em: Emision, clave: str, clave_firma: str | None = "clave"):
    return em.services.avanzar.execute(scope_de(em), clave, clave_firma)


def _poner_estado(em: Emision, clave: str, estado: str) -> None:
    doc = em.repo.obtener(clave_acceso=clave)
    doc.estado_sri = EstadoSri(estado)
    em.repo.actualizar_estado(doc)


@pytest.mark.unit
class TestRecorrido:
    def test_de_pendiente_a_autorizado_con_un_correo(self) -> None:
        em = _em()
        clave = _recibir(em)

        r = _avanzar(em, clave)

        assert r.is_success, r.error
        e = r.value
        assert (e.clave_acceso, e.numero, e.estado) == (clave, "001-002-000000015", "AUTORIZADO")
        assert e.correo_enviado_a == "maria@example.com" and e.aviso_correo is None
        assert len(em.mail_falso.enviados) == 1 and em.signer.calls[0][2] == "clave"

    def test_devuelta_en_recepcion_se_detiene_sin_consultar_la_autorizacion(self) -> None:
        em = _em()
        em.sri.recepcion = RecepcionResult("DEVUELTA", "ERROR EN LA ESTRUCTURA")
        clave = _recibir(em)

        r = _avanzar(em, clave)

        assert r.is_success and r.value.estado == "DEVUELTA" and r.value.mensaje_sri == "ERROR EN LA ESTRUCTURA"
        assert em.sri.consultados == [] and em.mail_falso.enviados == []

    def test_no_autorizado_queda_asi_con_su_mensaje_y_sin_correo(self) -> None:
        em = _em()
        em.sri.autorizacion = AutorizacionResult("NO AUTORIZADO", None, None, "FECHA EMISION EXTEMPORANEA")
        clave = _recibir(em)

        r = _avanzar(em, clave)

        assert r.is_success and r.value.estado == "NO AUTORIZADO"
        assert r.value.mensaje_sri == "FECHA EMISION EXTEMPORANEA" and em.mail_falso.enviados == []

    def test_si_el_sri_aun_no_registra_la_autorizacion_queda_recibida_con_aviso(self) -> None:
        em = _em()

        def sin_registro(clave, ambiente):
            raise RuntimeError("El SRI aún no registra la autorización del comprobante.")

        em.sri.autorizar = sin_registro
        clave = _recibir(em)

        r = _avanzar(em, clave)

        assert r.is_success and r.value.estado == "RECIBIDA"
        assert "aún no registra" in r.value.aviso and em.mail_falso.enviados == []

    def test_si_el_sri_no_recibe_queda_xml_generado_con_aviso(self) -> None:
        em = _em()

        def caido(xml_b64, ambiente):
            raise RuntimeError("SRI fuera de servicio")

        em.sri.enviar = caido
        clave = _recibir(em)

        r = _avanzar(em, clave)

        assert r.is_success and r.value.estado == "XML_GENERADO" and "fuera de servicio" in r.value.aviso

    def test_un_error_al_firmar_falla_y_deja_el_documento_pendiente(self) -> None:
        em = _em()

        def mala_clave(xml, p12, clave):
            raise RuntimeError("clave incorrecta")

        em.signer.sign = mala_clave
        clave = _recibir(em)

        r = _avanzar(em, clave)

        assert r.is_failure and "clave incorrecta" in r.error.message
        assert _estado(em, clave) == "PENDIENTE" and em.sri.enviados == []


@pytest.mark.unit
class TestReanudar:
    def test_desde_xml_generado_sin_contrasena_y_sin_volver_a_firmar(self) -> None:
        em = _em()
        clave = _recibir(em)
        em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), "clave", clave_acceso=clave))
        assert _estado(em, clave) == "XML_GENERADO" and len(em.signer.calls) == 1

        r = _avanzar(em, clave, clave_firma=None)

        assert r.is_success and r.value.estado == "AUTORIZADO" and len(em.signer.calls) == 1

    def test_desde_recibida_sin_contrasena(self) -> None:
        em = _em()
        clave = _recibir(em)
        em.create_xml.execute(CreateXMLFacturasInput(scope_de(em), "clave", clave_acceso=clave))
        em.send_sri.execute(scope_de(em), clave)
        assert _estado(em, clave) == "RECIBIDA"

        r = _avanzar(em, clave, clave_firma=None)

        assert r.is_success and r.value.estado == "AUTORIZADO" and len(em.sri.enviados) == 1

    @pytest.mark.parametrize("clave_firma", [None, "", "   "])
    def test_pendiente_exige_la_contrasena_y_no_cambia_nada(self, clave_firma) -> None:
        em = _em()
        clave = _recibir(em)

        r = _avanzar(em, clave, clave_firma)

        assert r.is_failure and "contraseña" in r.error.message
        assert _estado(em, clave) == "PENDIENTE" and em.signer.calls == []

    @pytest.mark.parametrize("estado", ["DEVUELTA", "NO AUTORIZADO", "ANULADO", "OTRO"])
    def test_estados_que_no_se_avanzan_se_rechazan(self, estado) -> None:
        em = _em()
        clave = _recibir(em)
        _poner_estado(em, clave, estado)

        r = _avanzar(em, clave)

        assert r.is_failure and estado in r.error.message and _estado(em, clave) == estado
        assert em.signer.calls == [] and em.sri.enviados == []

    def test_un_autorizado_no_reenvia_el_correo(self) -> None:
        em = _em()
        clave = _recibir(em)
        _avanzar(em, clave)

        r = _avanzar(em, clave, clave_firma=None)

        assert r.is_success and r.value.estado == "AUTORIZADO" and r.value.correo_enviado_a is None
        assert len(em.mail_falso.enviados) == 1

    def test_clave_inexistente_es_no_encontrada(self) -> None:
        em = _em()

        r = _avanzar(em, "0" * 49)

        assert r.is_failure and r.error.code == "ENTITY_NOT_FOUND"


@pytest.mark.unit
class TestAislamiento:
    def test_avanzar_un_documento_no_toca_los_otros_pendientes(self) -> None:
        em = _em()
        propia = _recibir(em, "000000015")
        otra = _recibir(em, "000000016")

        r = _avanzar(em, propia)

        assert r.value.estado == "AUTORIZADO" and _estado(em, otra) == "PENDIENTE"
        assert len(em.signer.calls) == 1 and len(em.sri.enviados) == 1 and len(em.sri.consultados) == 1
        assert len(em.mail_falso.enviados) == 1

    def test_cada_paso_con_clave_acceso_actua_solo_sobre_ese_documento(self) -> None:
        em = _em()
        a = _recibir(em, "000000015")
        b = _recibir(em, "000000016")
        scope = scope_de(em)

        em.create_xml.execute(CreateXMLFacturasInput(scope, "clave", clave_acceso=a))
        assert (_estado(em, a), _estado(em, b)) == ("XML_GENERADO", "PENDIENTE")
        em.create_xml.execute(CreateXMLFacturasInput(scope, "clave", clave_acceso=b))
        em.send_sri.execute(scope, a)
        assert (_estado(em, a), _estado(em, b)) == ("RECIBIDA", "XML_GENERADO")
        em.send_sri.execute(scope, b)
        em.authorize.execute(scope, a)
        assert (_estado(em, a), _estado(em, b)) == ("AUTORIZADO", "RECIBIDA")
        assert em.sri.consultados == [(a, 1)]

    def test_sin_clave_acceso_los_pasos_siguen_siendo_por_lote(self) -> None:
        em = _em()
        a = _recibir(em, "000000015")
        b = _recibir(em, "000000016")
        scope = scope_de(em)

        em.create_xml.execute(CreateXMLFacturasInput(scope, "clave"))
        em.send_sri.execute(scope)
        em.authorize.execute(scope)

        assert (_estado(em, a), _estado(em, b)) == ("AUTORIZADO", "AUTORIZADO")
