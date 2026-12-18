"""Rotacion de FIRMA_CLAVE_KEY: vuelve a cifrar las claves guardadas con la primera llave."""
from __future__ import annotations

import pytest
from cryptography.fernet import Fernet

from src.application.empresas.dtos.upsert_empresas_dto import UpsertEmpresaInput
from src.composition.rotar_claves_firma import main, rotar_claves
from src.infrastructure.adapters.cifrado.fernet_cifrador import FernetCifradorClaves
from src.infrastructure.persistence.in_memory.in_memory_repository import InMemoryEmpresasRepository

LLAVE_VIEJA = Fernet.generate_key().decode()
LLAVE_NUEVA = Fernet.generate_key().decode()


def _empresa(repo, ruc: str, token: str | None):
    empresa, _ = repo.upsert(UpsertEmpresaInput(
        id=None, ruc=ruc, razon_social="Empresa", direccion_matriz="Av. 1", firma_elec="/f.p12", logo="no-logo.png",
    ).to_domain())
    if token is not None:
        repo.guardar_clave_firma(empresa.id, token)
    return empresa


def _ruc(i: int) -> str:
    return f"1790{i:06d}001"


@pytest.mark.unit
class TestRotarClaves:
    def test_rota_a_la_llave_nueva(self) -> None:
        repo = InMemoryEmpresasRepository()
        emp = _empresa(repo, _ruc(1), FernetCifradorClaves([LLAVE_VIEJA]).cifrar("clave"))
        sin_clave = _empresa(repo, _ruc(2), None)

        assert rotar_claves(repo, FernetCifradorClaves([LLAVE_NUEVA, LLAVE_VIEJA])) == (1, 0, 0)

        token = repo.obtener(id=emp.id).firma_clave_cifrada
        assert FernetCifradorClaves([LLAVE_NUEVA]).descifrar(token) == "clave"
        assert repo.obtener(id=sin_clave.id).firma_clave_cifrada is None

    def test_token_ilegible_cuenta_como_fallida_y_no_se_toca(self) -> None:
        repo = InMemoryEmpresasRepository()
        emp = _empresa(repo, _ruc(1), "token-roto")

        assert rotar_claves(repo, FernetCifradorClaves([LLAVE_NUEVA])) == (0, 1, 0)
        assert repo.obtener(id=emp.id).firma_clave_cifrada == "token-roto"

    def test_recorre_todas_las_paginas(self) -> None:
        repo = InMemoryEmpresasRepository()
        token = FernetCifradorClaves([LLAVE_VIEJA]).cifrar("clave")
        for i in range(1, 251):
            _empresa(repo, _ruc(i), token)

        assert rotar_claves(repo, FernetCifradorClaves([LLAVE_NUEVA, LLAVE_VIEJA])) == (250, 0, 0)


@pytest.mark.unit
class TestMain:
    def test_sin_llave_configurada_sale_con_error(self, monkeypatch, capsys) -> None:
        monkeypatch.setattr("src.composition.rotar_claves_firma._cargar", lambda: (InMemoryEmpresasRepository(), ()))
        assert main() == 2
        assert "FIRMA_CLAVE_KEY" in capsys.readouterr().err

    def test_imprime_solo_conteos_y_falla_si_hubo_fallidas(self, monkeypatch, capsys) -> None:
        repo = InMemoryEmpresasRepository()
        token = FernetCifradorClaves([LLAVE_VIEJA]).cifrar("clave")
        _empresa(repo, _ruc(1), token)
        _empresa(repo, _ruc(2), "token-roto")
        monkeypatch.setattr("src.composition.rotar_claves_firma._cargar", lambda: (repo, (LLAVE_NUEVA, LLAVE_VIEJA)))

        assert main() == 1

        salida = capsys.readouterr()
        texto = salida.out + salida.err
        assert "1 rotada(s)" in texto and "1 fallida(s)" in texto
        assert token not in texto and "token-roto" not in texto and _ruc(1) not in texto
