from __future__ import annotations

import base64

import pytest

from src.domain.errors.domain_errors import DomainValidationError, FileNotFoundError
from src.infrastructure.adapters.storage.local_storage import LocalFileStorage


def _b64(datos: bytes) -> str:
    return base64.b64encode(datos).decode()


@pytest.mark.unit
def test_guarda_descarga_y_borra(tmp_path) -> None:
    storage = LocalFileStorage(tmp_path)

    storage.save_file(_b64(b"<xml/>"), "/comprobantes/1790011674001/a.xml", "application/xml")

    assert (tmp_path / "comprobantes" / "1790011674001" / "a.xml").read_bytes() == b"<xml/>"
    archivo = storage.download_file("/comprobantes/1790011674001/a.xml")
    assert archivo.nombre == "a.xml" and archivo.mime_type == "application/xml"
    assert base64.b64decode(archivo.b64) == b"<xml/>"
    assert storage.exists("/comprobantes/1790011674001/a.xml")

    storage.delete_file("/comprobantes/1790011674001/a.xml")
    assert storage.download_file("/comprobantes/1790011674001/a.xml") is None
    assert not storage.exists("/comprobantes/1790011674001/a.xml")


@pytest.mark.unit
def test_sobrescribe(tmp_path) -> None:
    storage = LocalFileStorage(tmp_path)
    storage.save_file(_b64(b"uno"), "/x/a.png", "image/png")
    storage.save_file(_b64(b"dos"), "/x/a.png", "image/png")
    assert base64.b64decode(storage.download_file("/x/a.png").b64) == b"dos"


@pytest.mark.unit
@pytest.mark.parametrize("ruta", ["/../fuera.txt", "../../etc/passwd", "/a/../../fuera"])
def test_rechaza_rutas_que_salen_de_la_carpeta(tmp_path, ruta) -> None:
    storage = LocalFileStorage(tmp_path / "base")
    with pytest.raises(DomainValidationError):
        storage.save_file(_b64(b"x"), ruta, "text/plain")
    assert not (tmp_path / "fuera.txt").exists()


@pytest.mark.unit
def test_borrar_inexistente_y_ruta_vacia(tmp_path) -> None:
    storage = LocalFileStorage(tmp_path)
    with pytest.raises(FileNotFoundError):
        storage.delete_file("/no/existe.xml")
    with pytest.raises(DomainValidationError):
        storage.download_file("")
    assert storage.exists("") is False
