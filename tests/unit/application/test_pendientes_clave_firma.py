"""Pendientes menores de la revision de la clave de firma cifrada."""
from __future__ import annotations

from dataclasses import replace

import pytest
from cryptography.fernet import Fernet

from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveDocumentosInput
from src.application.empresas.dtos.upsert_empresas_dto import UpsertEmpresaInput
from src.application.empresas.use_cases.upsert_empresa import UpsertEmpresaUseCase
from src.composition.rotar_claves_firma import rotar_claves
from src.infrastructure.adapters.cifrado.fernet_cifrador import FernetCifradorClaves
from src.infrastructure.persistence.in_memory.in_memory_repository import InMemoryEmpresasRepository
from tests.helpers.emision_fixtures import Emision, factura_payload
from tests.helpers.emision_tipos import scope_de
from tests.unit.application.test_emision_clave_guardada import LoggerEspia

RUC = "1790011674001"
TOKEN = "gAAAA-token-secreto"
LLAVE_VIEJA = Fernet.generate_key().decode()
LLAVE_NUEVA = Fernet.generate_key().decode()


def _datos(**extra) -> dict:
    return dict(id=None, ruc=RUC, razon_social="Empresa Uno SA", direccion_matriz="Av. 1",
                firma_elec="/firmas/x.p12", logo="no-logo.png", **extra)


@pytest.fixture
def repo() -> InMemoryEmpresasRepository:
    return InMemoryEmpresasRepository()


@pytest.mark.unit
class TestReprSinTextoCifrado:
    def test_repr_de_empresa_no_muestra_la_clave_cifrada(self) -> None:
        empresa = replace(UpsertEmpresaInput(**_datos()).to_domain(), firma_clave_cifrada=TOKEN)
        assert TOKEN not in repr(empresa) and TOKEN not in str(empresa)


@pytest.mark.unit
class TestUpsertGeneral:
    def test_respuesta_del_upsert_incluye_la_bandera(self, repo) -> None:
        creada = UpsertEmpresaUseCase(repository=repo).execute(UpsertEmpresaInput(**_datos())).unwrap()
        repo.guardar_clave_firma(creada.id, TOKEN)

        out = UpsertEmpresaUseCase(repository=repo).execute(UpsertEmpresaInput(**_datos(telefono="022222222"))).unwrap()

        assert out.firma_clave_guardada is True and TOKEN not in repr(out.__dict__)

    def test_empresa_nueva_sin_firma_vence(self, repo) -> None:
        out = UpsertEmpresaUseCase(repository=repo).execute(UpsertEmpresaInput(**_datos())).unwrap()
        assert out.firma_vence is None and out.firma_clave_guardada is False


@pytest.mark.unit
class TestRotacionNoPisaUnaClaveNueva:
    def test_clave_cambiada_durante_la_rotacion_se_omite(self, repo) -> None:
        creada, _ = repo.upsert(UpsertEmpresaInput(**_datos()).to_domain())
        repo.guardar_clave_firma(creada.id, FernetCifradorClaves([LLAVE_VIEJA]).cifrar("vieja"))
        nueva = FernetCifradorClaves([LLAVE_NUEVA]).cifrar("nueva")

        original = repo.listar

        def listar_y_resubir(*a, **kw):  # la empresa sube otra firma justo despues de que se leyeron las claves
            resultado = original(*a, **kw)
            repo.guardar_clave_firma(creada.id, nueva)
            return resultado

        repo.listar = listar_y_resubir

        assert rotar_claves(repo, FernetCifradorClaves([LLAVE_NUEVA, LLAVE_VIEJA])) == (0, 0, 1)
        assert repo.obtener(id=creada.id).firma_clave_cifrada == nueva

    def test_reemplazar_clave_solo_si_coincide(self, repo) -> None:
        creada, _ = repo.upsert(UpsertEmpresaInput(**_datos()).to_domain())
        repo.guardar_clave_firma(creada.id, "a")
        assert repo.reemplazar_clave_firma(creada.id, "otra", "b") is False
        assert repo.reemplazar_clave_firma(creada.id, "a", "b") is True
        assert repo.obtener(id=creada.id).firma_clave_cifrada == "b"


@pytest.mark.unit
class TestCrearXmlSinClaveNoEsUnErrorDelSistema:
    def test_sin_clave_registra_warning_sin_traza(self) -> None:
        logger = LoggerEspia()
        em = Emision(logger=logger)
        em.receive.execute(ReceiveDocumentosInput(scope_de(em), [factura_payload()]))

        r = em.services.create_xml.execute(CreateXMLFacturasInput(scope_de(em)))

        assert r.is_failure and r.error.message == "Se necesita la contraseña de la firma."
        (ev,) = [e for e in logger.eventos if e["evento"].startswith("factura.xml.")]
        assert ev["nivel"] == "warning" and ev["evento"] == "factura.xml.rechazado"
        assert ev.get("exc") is None
