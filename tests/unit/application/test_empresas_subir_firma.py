"""Subida de la firma electronica (.p12) de la empresa emisora: PUT /api/empresas/<ruc>/firma."""
from __future__ import annotations

import base64
from datetime import date, datetime, timedelta, timezone

import pytest
from types import SimpleNamespace
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

from src.application.empresas.dtos.upsert_empresas_dto import UpsertEmpresaInput
from src.application.empresas.use_cases.upsert_empresa import UpsertEmpresaUseCase
from src.application.logs.ports.activity_logger import ActivityLogger
from src.application.empresas.use_cases.subir_firma import SubirFirmaEmpresaUseCase
from src.infrastructure.persistence.in_memory.in_memory_repository import InMemoryEmpresasRepository
from tests.helpers.emision_fixtures import FakeFileStorage

AHORA = datetime(2026, 10, 28, 12, 0, 0)
RUC = "1790011674001"
CLAVE = "clave-secreta-123"
RUTA = f"/firmas/{RUC}/{RUC}.p12"
MAXIMO = 262_144


def hacer_p12(clave: str = CLAVE, vence: datetime | None = None, con_certificado: bool = True) -> bytes:
    vence = vence or (AHORA + timedelta(days=365))
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    nombre = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "FIRMA DE PRUEBA")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(nombre).issuer_name(nombre).public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before((vence - timedelta(days=700)).replace(tzinfo=timezone.utc))
        .not_valid_after(vence.replace(tzinfo=timezone.utc))
        .sign(key, hashes.SHA256())
    )
    return pkcs12.serialize_key_and_certificates(
        b"firma", key, cert if con_certificado else None, None,
        serialization.BestAvailableEncryption(clave.encode()),
    )


def _b64(datos: bytes) -> str:
    return base64.b64encode(datos).decode()


class LoggerEspia(ActivityLogger):
    def __init__(self) -> None:
        self.eventos: list[dict] = []

    def log(self, nivel, evento, mensaje, **kw) -> None:
        self.eventos.append({"nivel": nivel, "evento": evento, "mensaje": mensaje, **kw})


@pytest.fixture
def mundo():
    m = SimpleNamespace(repo=InMemoryEmpresasRepository(), logger=LoggerEspia(), storage=FakeFileStorage())
    m.caso = SubirFirmaEmpresaUseCase(
        repository=m.repo, file_storage=m.storage, logger=m.logger, reloj=lambda: AHORA
    )

    def crear(ruc: str, **extra):
        datos = dict(
            id=None, ruc=ruc, razon_social="Empresa Uno SA", direccion_matriz="Av. 1",
            firma_elec="FIRMA-ANTERIOR", logo="no-logo.png", telefono="022222222",
        )
        datos.update(extra)
        return UpsertEmpresaUseCase(repository=m.repo).execute(UpsertEmpresaInput(**datos)).unwrap()

    m.crear = crear
    crear(RUC)
    return m


def _subir(m, contenido, clave=CLAVE, ruc=RUC):
    return m.caso.execute(ruc, contenido, clave)


def _intacta(m) -> None:
    e = m.repo.obtener(ruc=RUC)
    assert str(e.firma_elec) == "FIRMA-ANTERIOR" and e.firma_vence is None
    assert m.storage.files == {} and m.logger.eventos == []


@pytest.mark.unit
class TestSubirFirma:
    def test_firma_valida_se_guarda_y_vence_como_el_certificado(self, mundo) -> None:
        vence = datetime(2028, 3, 15, 10, 30)
        p12 = hacer_p12(vence=vence)

        r = _subir(mundo, _b64(p12))

        assert r.is_success
        assert mundo.storage.files == {RUTA: (_b64(p12), "application/x-pkcs12")}
        e = mundo.repo.obtener(ruc=RUC)
        assert str(e.firma_elec) == RUTA and e.firma_vence == date(2028, 3, 15)
        assert r.value.firma_vence == date(2028, 3, 15)
        assert str(e.telefono) == "022222222"

    def test_clave_incorrecta_400_sin_tocar_nada(self, mundo) -> None:
        r = _subir(mundo, _b64(hacer_p12()), clave="otra-clave")

        assert r.is_failure and r.error.code == "DOMAIN_VALIDATION_ERROR"
        assert r.error.message == "La clave no abre el archivo de firma"
        _intacta(mundo)

    def test_archivo_corrupto_400(self, mundo) -> None:
        r = _subir(mundo, _b64(b"esto no es un p12"))

        assert r.is_failure and r.error.message == "El archivo de firma no es válido"
        _intacta(mundo)

    def test_sin_certificado_400(self, mundo) -> None:
        r = _subir(mundo, _b64(hacer_p12(con_certificado=False)))

        assert r.is_failure and r.error.message == "El archivo de firma no es válido"
        _intacta(mundo)

    def test_firma_vencida_400(self, mundo) -> None:
        r = _subir(mundo, _b64(hacer_p12(vence=AHORA - timedelta(days=1))))

        assert r.is_failure and r.error.message == "La firma está vencida"
        _intacta(mundo)

    def test_vencimiento_exactamente_igual_al_reloj_se_acepta(self, mundo) -> None:
        mundo.caso.reloj = lambda: datetime(2028, 3, 15, 10, 0, 0)

        r = _subir(mundo, _b64(hacer_p12(vence=datetime(2028, 3, 15, 10, 0, 0))))

        assert r.is_success and r.value.firma_vence == date(2028, 3, 15)

    def test_reloj_adelantado_vence(self, mundo) -> None:
        mundo.caso.reloj = lambda: AHORA + timedelta(days=400)

        r = _subir(mundo, _b64(hacer_p12()))

        assert r.is_failure and r.error.message == "La firma está vencida"
        _intacta(mundo)

    @pytest.mark.parametrize("contenido", ["###no-base64###", "abc", "", "aGk"])
    def test_base64_invalido_400(self, mundo, contenido) -> None:
        r = _subir(mundo, contenido)

        assert r.is_failure and r.error.code == "DOMAIN_VALIDATION_ERROR"
        _intacta(mundo)

    @pytest.mark.parametrize("contenido", [None, 123, ["x"], {"a": 1}, b"bytes"])
    def test_contenido_que_no_es_texto_400(self, mundo, contenido) -> None:
        r = _subir(mundo, contenido)

        assert r.is_failure and r.error.code == "DOMAIN_VALIDATION_ERROR"
        _intacta(mundo)

    @pytest.mark.parametrize("clave", [None, 123, "", ["x"], b"x"])
    def test_clave_que_no_es_texto_400(self, mundo, clave) -> None:
        r = _subir(mundo, _b64(hacer_p12()), clave=clave)

        assert r.is_failure and r.error.code == "DOMAIN_VALIDATION_ERROR"
        _intacta(mundo)

    def test_limite_de_tamano(self, mundo) -> None:
        r = _subir(mundo, _b64(b"\x00" * (MAXIMO + 1)))
        assert r.is_failure and r.error.message == "La firma no puede superar los 256 KB"
        _intacta(mundo)

        # exactamente en el limite pasa la validacion de tamano (y falla despues por no ser un p12)
        r = _subir(mundo, _b64(b"\x00" * MAXIMO))
        assert r.is_failure and r.error.message == "El archivo de firma no es válido"

    def test_la_firma_anterior_se_conserva_tras_cada_fallo(self, mundo) -> None:
        assert _subir(mundo, _b64(hacer_p12())).is_success
        antes = dict(mundo.storage.files)
        vence = mundo.repo.obtener(ruc=RUC).firma_vence
        mundo.logger.eventos.clear()

        for contenido, clave in [
            (_b64(hacer_p12()), "mala"), ("###", CLAVE), (_b64(b"basura"), CLAVE),
            (_b64(hacer_p12(vence=AHORA - timedelta(days=1))), CLAVE), (None, CLAVE),
        ]:
            assert _subir(mundo, contenido, clave=clave).is_failure

        assert mundo.storage.files == antes
        e = mundo.repo.obtener(ruc=RUC)
        assert str(e.firma_elec) == RUTA and e.firma_vence == vence
        assert mundo.logger.eventos == []

    def test_resubir_sobrescribe_y_actualiza_el_vencimiento(self, mundo) -> None:
        _subir(mundo, _b64(hacer_p12(vence=datetime(2027, 1, 1))))
        nuevo = hacer_p12(vence=datetime(2029, 6, 30))

        assert _subir(mundo, _b64(nuevo)).is_success

        assert mundo.storage.files == {RUTA: (_b64(nuevo), "application/x-pkcs12")}
        assert mundo.repo.obtener(ruc=RUC).firma_vence == date(2029, 6, 30)

    def test_empresa_inexistente(self, mundo) -> None:
        r = _subir(mundo, _b64(hacer_p12()), ruc="0990000001001")

        assert r.is_failure and r.error.code == "ENTITY_NOT_FOUND"
        assert mundo.storage.files == {} and mundo.logger.eventos == []

    def test_registra_el_evento_sin_clave_ni_contenido(self, mundo) -> None:
        p12 = hacer_p12(vence=datetime(2028, 3, 15))
        r = _subir(mundo, _b64(p12))

        (ev,) = mundo.logger.eventos
        assert ev["nivel"] == "info" and ev["evento"] == "empresa.firma_actualizada"
        assert ev["id_empresa"] == mundo.repo.obtener(ruc=RUC).id
        assert ev["contexto"] == {"vence": "2028-03-15"}
        for secreto in (CLAVE, _b64(p12)):
            assert secreto not in repr(ev) and secreto not in repr(r)

    def test_errores_no_filtran_la_clave_ni_el_contenido(self, mundo) -> None:
        contenido = _b64(hacer_p12())
        r = _subir(mundo, contenido, clave="otra-clave-secreta")

        assert "otra-clave-secreta" not in repr(r) and contenido not in repr(r)

    def test_si_el_storage_falla_no_cambia_la_empresa_ni_registra(self, mundo) -> None:
        def falla(*_a, **_k):
            raise RuntimeError("storage caido")

        mundo.storage.save_file = falla

        with pytest.raises(RuntimeError):
            _subir(mundo, _b64(hacer_p12()))
        e = mundo.repo.obtener(ruc=RUC)
        assert str(e.firma_elec) == "FIRMA-ANTERIOR" and e.firma_vence is None and mundo.logger.eventos == []


@pytest.mark.unit
class TestFirmaVenceSePreservaAlEditar:
    def test_subir_logo_no_borra_firma_vence(self, mundo) -> None:
        from src.application.empresas.use_cases.subir_logo import SubirLogoEmpresaUseCase

        _subir(mundo, _b64(hacer_p12(vence=datetime(2028, 3, 15))))
        logo = SubirLogoEmpresaUseCase(repository=mundo.repo, file_storage=mundo.storage, logger=mundo.logger)

        assert logo.execute(RUC, _b64(b"\x89PNG\r\n\x1a\n" + b"x" * 20)).is_success

        assert mundo.repo.obtener(ruc=RUC).firma_vence == date(2028, 3, 15)


@pytest.mark.unit
class TestRepositorioNoConservaFirmaVence:
    def test_upsert_por_api_con_la_misma_firma_deja_vence_en_none(self, mundo) -> None:
        _subir(mundo, _b64(hacer_p12(vence=datetime(2028, 3, 15))))
        e = mundo.repo.obtener(ruc=RUC)
        assert e.firma_vence == date(2028, 3, 15)

        # POST /api/empresas: misma ruta de firma (renovada por fuera), sin firma_vence.
        UpsertEmpresaUseCase(repository=mundo.repo).execute(UpsertEmpresaInput(
            id=e.id, ruc=RUC, razon_social="Empresa Uno SA", direccion_matriz="Av. 1",
            firma_elec=str(e.firma_elec), logo="no-logo.png",
        )).unwrap()

        assert mundo.repo.obtener(ruc=RUC).firma_vence is None
