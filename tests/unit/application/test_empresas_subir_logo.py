"""Subida del logo de la empresa emisora: PUT /api/empresas/<ruc>/logo."""
from __future__ import annotations

import base64
from datetime import datetime

import pytest
from types import SimpleNamespace

from src.application.empresas.dtos.upsert_empresas_dto import UpsertEmpresaInput
from src.application.empresas.use_cases.upsert_empresa import UpsertEmpresaUseCase
from src.application.logs.ports.activity_logger import ActivityLogger
from src.application.empresas.use_cases.subir_logo import SubirLogoEmpresaUseCase
from src.infrastructure.persistence.in_memory.in_memory_repository import InMemoryEmpresasRepository
from tests.helpers.emision_fixtures import FakeFileStorage

AHORA = datetime(2026, 10, 28, 12, 0, 0)
RUC = "1790011674001"
PNG = b"\x89PNG\r\n\x1a\n" + b"datos"
JPG = b"\xff\xd8\xff\xe0" + b"datos"
MAXIMO = 524_288


def _b64(datos: bytes) -> str:
    return base64.b64encode(datos).decode()


def _relleno(cabecera: bytes, total: int) -> bytes:
    return cabecera + b"\x00" * (total - len(cabecera))


class LoggerEspia(ActivityLogger):
    def __init__(self) -> None:
        self.eventos: list[dict] = []

    def log(self, nivel, evento, mensaje, **kw) -> None:
        self.eventos.append({"nivel": nivel, "evento": evento, "mensaje": mensaje, **kw})


@pytest.fixture
def mundo():
    m = SimpleNamespace(repo=InMemoryEmpresasRepository(), logger=LoggerEspia(), storage=FakeFileStorage())
    m.caso = SubirLogoEmpresaUseCase(repository=m.repo, file_storage=m.storage, logger=m.logger)

    def crear(ruc: str, **extra):
        datos = dict(
            id=None, ruc=ruc, razon_social="Empresa Uno SA", direccion_matriz="Av. 1",
            firma_elec="FIRMA", logo="no-logo.png", telefono="022222222",
        )
        datos.update(extra)
        return UpsertEmpresaUseCase(repository=m.repo).execute(UpsertEmpresaInput(**datos)).unwrap()

    m.crear = crear
    crear(RUC)
    return m


def _subir(m, contenido, ruc=RUC):
    return m.caso.execute(ruc, contenido)


@pytest.mark.unit
class TestSubirLogo:
    def test_png_valido_se_guarda_y_actualiza_la_empresa(self, mundo) -> None:
        r = _subir(mundo, _b64(PNG))

        assert r.is_success
        assert mundo.storage.files == {f"/logos/{RUC}/{RUC}.png": (_b64(PNG), "image/png")}
        e = mundo.repo.obtener(ruc=RUC)
        assert str(e.logo) == f"/logos/{RUC}/{RUC}.png" and str(r.value.logo) == str(e.logo)
        assert str(e.telefono) == "022222222" and str(e.firma_elec) == "FIRMA"

    def test_jpeg_valido(self, mundo) -> None:
        assert _subir(mundo, _b64(JPG)).is_success

        assert mundo.storage.files == {f"/logos/{RUC}/{RUC}.jpg": (_b64(JPG), "image/jpeg")}
        assert str(mundo.repo.obtener(ruc=RUC).logo) == f"/logos/{RUC}/{RUC}.jpg"

    def test_el_tipo_se_juzga_por_los_bytes(self, mundo) -> None:
        # contenido PNG aunque el cliente lo llame jpg: se guarda como png
        assert _subir(mundo, _b64(PNG)).is_success
        assert list(mundo.storage.files) == [f"/logos/{RUC}/{RUC}.png"]

    @pytest.mark.parametrize("contenido", ["###no-base64###", "abc", "", "aGk"])
    def test_base64_invalido_400(self, mundo, contenido) -> None:
        r = _subir(mundo, contenido)

        assert r.is_failure and r.error.code == "DOMAIN_VALIDATION_ERROR"
        assert mundo.storage.files == {} and str(mundo.repo.obtener(ruc=RUC).logo) == "no-logo.png"

    @pytest.mark.parametrize("contenido", [None, 123, ["x"], {"a": 1}, b"bytes"])
    def test_contenido_que_no_es_texto_400(self, mundo, contenido) -> None:
        r = _subir(mundo, contenido)

        assert r.is_failure and r.error.code == "DOMAIN_VALIDATION_ERROR" and mundo.storage.files == {}

    def test_texto_con_cabecera_falsa_400(self, mundo) -> None:
        r = _subir(mundo, _b64(b"PNG\r\n esto es texto"))

        assert r.is_failure and r.error.code == "DOMAIN_VALIDATION_ERROR"
        assert mundo.storage.files == {} and mundo.logger.eventos == []

    def test_limite_de_tamano(self, mundo) -> None:
        exceso = _subir(mundo, _b64(_relleno(PNG, MAXIMO + 1)))
        assert exceso.is_failure and exceso.error.code == "DOMAIN_VALIDATION_ERROR"
        assert mundo.storage.files == {}

        assert _subir(mundo, _b64(_relleno(PNG, MAXIMO))).is_success

    def test_cambiar_de_formato_borra_el_anterior(self, mundo) -> None:
        _subir(mundo, _b64(PNG))

        assert _subir(mundo, _b64(JPG)).is_success

        assert list(mundo.storage.files) == [f"/logos/{RUC}/{RUC}.jpg"]

    def test_mismo_formato_sobrescribe_sin_borrar(self, mundo) -> None:
        _subir(mundo, _b64(PNG))
        nuevo = PNG + b"mas"

        assert _subir(mundo, _b64(nuevo)).is_success
        assert mundo.storage.files == {f"/logos/{RUC}/{RUC}.png": (_b64(nuevo), "image/png")}

    def test_no_borra_el_marcador_ni_rutas_ajenas(self, mundo) -> None:
        mundo.storage.files["/logos/otro/ajeno.jpg"] = ("x", "image/jpeg")
        mundo.storage.files["no-logo.png"] = ("x", "image/png")

        assert _subir(mundo, _b64(PNG)).is_success

        assert "/logos/otro/ajeno.jpg" in mundo.storage.files and "no-logo.png" in mundo.storage.files

    def test_logo_previo_con_ruta_fuera_de_la_carpeta_no_se_borra(self, mundo) -> None:
        mundo.crear("0990000001001", logo="/logos/otro/otro.jpg")
        mundo.storage.files["/logos/otro/otro.jpg"] = ("x", "image/jpeg")
        ruc = "0990000001001"

        assert _subir(mundo, _b64(PNG), ruc=ruc).is_success

        assert "/logos/otro/otro.jpg" in mundo.storage.files
        assert f"/logos/{ruc}/{ruc}.png" in mundo.storage.files

    def test_falla_de_validacion_deja_el_logo_anterior(self, mundo) -> None:
        _subir(mundo, _b64(PNG))
        antes = dict(mundo.storage.files)
        mundo.logger.eventos.clear()

        assert _subir(mundo, "###").is_failure

        assert mundo.storage.files == antes
        assert str(mundo.repo.obtener(ruc=RUC).logo) == f"/logos/{RUC}/{RUC}.png"
        assert mundo.logger.eventos == []

    def test_empresa_inexistente(self, mundo) -> None:
        r = _subir(mundo, _b64(PNG), ruc="0990000001001")

        assert r.is_failure and r.error.code == "ENTITY_NOT_FOUND"
        assert mundo.storage.files == {} and mundo.logger.eventos == []

    def test_registra_el_evento_sin_contenido(self, mundo) -> None:
        _subir(mundo, _b64(PNG))

        (ev,) = mundo.logger.eventos
        assert ev["nivel"] == "info"
        assert ev["evento"] == "empresa.logo_actualizado"
        assert ev["id_empresa"] == mundo.repo.obtener(ruc=RUC).id
        assert "contexto" not in ev or not ev["contexto"]
        assert _b64(PNG) not in repr(ev)

    def test_si_el_storage_falla_no_cambia_la_empresa_ni_registra(self, mundo) -> None:
        def falla(*_a, **_k):
            raise RuntimeError("storage caido")

        mundo.storage.save_file = falla

        with pytest.raises(RuntimeError):
            _subir(mundo, _b64(PNG))
        assert str(mundo.repo.obtener(ruc=RUC).logo) == "no-logo.png" and mundo.logger.eventos == []


@pytest.mark.unit
class TestFallosDeInfraestructura:
    def test_si_borrar_el_anterior_falla_la_subida_igual_se_completa(self, mundo) -> None:
        _subir(mundo, _b64(PNG))
        mundo.logger.eventos.clear()

        def falla(_ruta):
            raise RuntimeError("storage caido")

        mundo.storage.delete_file = falla

        r = _subir(mundo, _b64(JPG))

        assert r.is_success
        assert str(mundo.repo.obtener(ruc=RUC).logo) == f"/logos/{RUC}/{RUC}.jpg"
        eventos = [e["evento"] for e in mundo.logger.eventos]
        assert "empresa.logo_actualizado" in eventos and "empresa.logo_archivo_anterior_no_borrado" in eventos
        assert _b64(JPG) not in repr(mundo.logger.eventos)

    @pytest.mark.parametrize("previo, nuevo", [(PNG, PNG + b"mas"), (PNG, JPG)])
    def test_si_el_upsert_falla_no_cambia_nada_ni_borra_ni_registra(self, mundo, previo, nuevo) -> None:
        _subir(mundo, _b64(previo))
        antes = mundo.repo.obtener(ruc=RUC)
        mundo.logger.eventos.clear()
        borrados = []
        mundo.storage.delete_file = borrados.append

        def falla(_e):
            raise RuntimeError("bd caida")

        mundo.repo.upsert = falla

        with pytest.raises(RuntimeError):
            _subir(mundo, _b64(nuevo))

        assert mundo.repo.obtener(ruc=RUC) == antes
        assert borrados == [] and mundo.logger.eventos == []
