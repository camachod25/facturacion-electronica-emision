"""Firmar sin enviar clave_firma: se usa la clave guardada (cifrada) de la empresa."""
from __future__ import annotations

import pytest
from cryptography.fernet import Fernet

from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveDocumentosInput
from src.application.empresas.ports.cifrador_claves import CifradorDeshabilitado
from src.application.logs.ports.activity_logger import ActivityLogger
from src.domain.errors.domain_errors import DomainValidationError
from src.infrastructure.adapters.cifrado.fernet_cifrador import FernetCifradorClaves
from tests.helpers.emision_fixtures import Emision, factura_payload
from tests.helpers.emision_tipos import scope_de

LLAVE = Fernet.generate_key().decode()
OTRA_LLAVE = Fernet.generate_key().decode()
CLAVE_GUARDADA = "clave-guardada-123"


class LoggerEspia(ActivityLogger):
    def __init__(self) -> None:
        self.eventos: list[dict] = []

    def log(self, nivel, evento, mensaje, **kw) -> None:
        self.eventos.append({"nivel": nivel, "evento": evento, "mensaje": mensaje, **kw})


def _emision(con_clave: bool = True) -> Emision:
    logger = LoggerEspia()
    em = Emision(logger=logger)
    em.logger = logger
    cifrador = FernetCifradorClaves([LLAVE])
    em.services.create_xml.cifrador = cifrador
    em.token = None
    if con_clave:
        em.token = cifrador.cifrar(CLAVE_GUARDADA)
        em.empresas.guardar_clave_firma(em.id_empresa, em.token)
    r = em.receive.execute(ReceiveDocumentosInput(scope_de(em), [factura_payload()]))
    assert r.value.processed == 1, r.value.errors
    em.clave_acceso = em.repo.listar_por_estado(em.id_empresa)[0].clave_acceso.valor
    return em


def _estado(em: Emision) -> str:
    return em.repo.obtener(clave_acceso=em.clave_acceso).estado_sri.valor


def _claves_firmadas(em: Emision) -> list[str]:
    return [password for _, _, password in em.signer.calls]


@pytest.mark.unit
class TestCrearXmlConClaveGuardada:
    def test_sin_clave_enviada_usa_la_guardada(self) -> None:
        em = _emision()

        r = em.services.create_xml.execute(CreateXMLFacturasInput(scope_de(em)))

        assert r.is_success and r.value.processed == 1
        assert _claves_firmadas(em) == [CLAVE_GUARDADA] and _estado(em) == "XML_GENERADO"
        assert CLAVE_GUARDADA not in repr(em.logger.eventos) and em.token not in repr(em.logger.eventos)

    def test_clave_enviada_tiene_prioridad(self) -> None:
        em = _emision()

        em.services.create_xml.execute(CreateXMLFacturasInput(scope_de(em), "otra"))

        assert _claves_firmadas(em) == ["otra"]

    def test_sin_enviada_ni_guardada_error_y_documento_pendiente(self) -> None:
        em = _emision(con_clave=False)

        r = em.services.create_xml.execute(CreateXMLFacturasInput(scope_de(em)))

        assert r.is_failure and r.error.message == "Se necesita la contraseña de la firma."
        assert _estado(em) == "PENDIENTE" and em.signer.calls == []

    def test_llave_cambiada_error_claro_sin_filtrar_la_clave(self) -> None:
        em = _emision()
        em.services.create_xml.cifrador = FernetCifradorClaves([OTRA_LLAVE])

        r = em.services.create_xml.execute(CreateXMLFacturasInput(scope_de(em)))

        assert r.is_failure
        assert r.error.message == "La clave guardada de la firma no se puede descifrar; vuelva a subir la firma"
        eventos = repr(em.logger.eventos)
        assert em.token not in eventos and CLAVE_GUARDADA not in eventos
        assert _estado(em) == "PENDIENTE" and em.signer.calls == []

    def test_sin_pendientes_no_exige_clave(self) -> None:
        em = _emision(con_clave=False)
        em.services.create_xml.execute(CreateXMLFacturasInput(scope_de(em), "x"))

        r = em.services.create_xml.execute(CreateXMLFacturasInput(scope_de(em)))

        assert r.is_success and r.value.processed == 0

    def test_exigir_clave_guardada(self) -> None:
        _emision().services.create_xml.exigir_clave_guardada("1790011674001")  # no lanza
        with pytest.raises(DomainValidationError, match="Se necesita la contraseña de la firma."):
            _emision(con_clave=False).services.create_xml.exigir_clave_guardada("1790011674001")

    def test_exigir_clave_guardada_sin_llave_configurada(self) -> None:
        em = _emision()
        em.services.create_xml.cifrador = CifradorDeshabilitado()
        with pytest.raises(DomainValidationError, match="No está configurada FIRMA_CLAVE_KEY"):
            em.services.create_xml.exigir_clave_guardada("1790011674001")

    def test_clave_guardada_sin_llave_configurada_lo_dice(self) -> None:
        em = _emision()
        em.services.create_xml.cifrador = CifradorDeshabilitado()

        r = em.services.create_xml.execute(CreateXMLFacturasInput(scope_de(em)))

        assert r.is_failure and "No está configurada FIRMA_CLAVE_KEY" in r.error.message
        assert _estado(em) == "PENDIENTE"


@pytest.mark.unit
class TestDto:
    @pytest.mark.parametrize("valor", ["", "   ", 123])
    def test_clave_firma_invalida(self, valor) -> None:
        em = _emision(con_clave=False)
        with pytest.raises(DomainValidationError) as e:
            CreateXMLFacturasInput(scope_de(em), valor)
        assert e.value.message == "clave_firma debe ser texto no vacío."


@pytest.mark.unit
class TestAvanzarYEmitir:
    def test_avanzar_pendiente_sin_clave_usa_la_guardada(self) -> None:
        em = _emision()

        r = em.services.avanzar.execute(scope_de(em), em.clave_acceso)

        assert r.is_success, r.error
        assert _claves_firmadas(em) == [CLAVE_GUARDADA] and r.value.estado == "AUTORIZADO"

    def test_avanzar_pendiente_sin_ninguna_clave(self) -> None:
        em = _emision(con_clave=False)

        r = em.services.avanzar.execute(scope_de(em), em.clave_acceso)

        assert r.is_failure and r.error.message == "Se necesita la contraseña de la firma."
        assert _estado(em) == "PENDIENTE"

    def test_emitir_sin_clave_usa_la_guardada(self) -> None:
        em = _emision()

        r = em.services.emitir.execute(scope_de(em), None, [factura_payload(secuencial="000000016")])

        assert r.is_success, r.error
        assert _claves_firmadas(em) == [CLAVE_GUARDADA, CLAVE_GUARDADA]
