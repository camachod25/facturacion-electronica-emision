"""Cifrado de la clave de la firma electronica (FIRMA_CLAVE_KEY, Fernet)."""
from __future__ import annotations

import pytest
from cryptography.fernet import Fernet

from src.application.empresas.ports.cifrador_claves import CifradorDeshabilitado, ClaveNoDescifrableError
from src.composition.config import AppConfig
from src.domain.errors.domain_errors import DomainValidationError
from src.infrastructure.adapters.cifrado.fernet_cifrador import FernetCifradorClaves

LLAVE_A = Fernet.generate_key().decode()
LLAVE_B = Fernet.generate_key().decode()
MENSAJE_NO_DESCIFRA = "La clave guardada de la firma no se puede descifrar; vuelva a subir la firma"


@pytest.mark.unit
class TestFernetCifradorClaves:
    def test_cifra_y_descifra_ida_y_vuelta(self) -> None:
        c = FernetCifradorClaves([LLAVE_A])
        token = c.cifrar("clave-123")
        assert token != "clave-123" and "clave-123" not in token
        assert c.descifrar(token) == "clave-123" and c.habilitado

    def test_llave_vieja_en_segundo_lugar_sigue_descifrando(self) -> None:
        token = FernetCifradorClaves([LLAVE_A]).cifrar("x")
        assert FernetCifradorClaves([LLAVE_B, LLAVE_A]).descifrar(token) == "x"

    def test_la_primera_llave_es_la_que_cifra(self) -> None:
        token = FernetCifradorClaves([LLAVE_B, LLAVE_A]).cifrar("x")
        assert FernetCifradorClaves([LLAVE_B]).descifrar(token) == "x"

    def test_token_de_otra_llave_lanza_error_sin_detalles(self) -> None:
        token = FernetCifradorClaves([LLAVE_A]).cifrar("x")
        with pytest.raises(ClaveNoDescifrableError) as e:
            FernetCifradorClaves([LLAVE_B]).descifrar(token)
        assert str(e.value) == MENSAJE_NO_DESCIFRA
        assert e.value.__cause__ is None and e.value.__suppress_context__

    def test_token_basura_lanza_error_sin_detalles(self) -> None:
        with pytest.raises(ClaveNoDescifrableError):
            FernetCifradorClaves([LLAVE_A]).descifrar("no-es-un-token")

    def test_llave_invalida_falla_sin_repetirla(self) -> None:
        with pytest.raises(ValueError) as e:
            FernetCifradorClaves(["no-es-una-llave"])
        assert "no-es-una-llave" not in str(e.value)
        assert e.value.__cause__ is None and e.value.__suppress_context__

    def test_sin_llaves_falla(self) -> None:
        with pytest.raises(ValueError):
            FernetCifradorClaves([])


@pytest.mark.unit
class TestCifradorDeshabilitado:
    def test_no_cifra_ni_descifra(self) -> None:
        c = CifradorDeshabilitado()
        assert not c.habilitado
        with pytest.raises(DomainValidationError) as e:
            c.cifrar("x")
        assert e.value.message == "No está configurada FIRMA_CLAVE_KEY: no se puede guardar la clave de la firma"
        with pytest.raises(DomainValidationError) as e:
            c.descifrar("x")
        assert e.value.message == (
            "No está configurada FIRMA_CLAVE_KEY: no se puede usar la clave guardada de la firma"
        )


@pytest.mark.unit
class TestConfig:
    def test_config_separa_llaves(self, monkeypatch) -> None:
        monkeypatch.setenv("FIRMA_CLAVE_KEY", f" {LLAVE_A} ,{LLAVE_B},")
        assert AppConfig.from_env().firma_clave_keys == (LLAVE_A, LLAVE_B)

    def test_config_sin_llave(self, monkeypatch) -> None:
        monkeypatch.delenv("FIRMA_CLAVE_KEY", raising=False)
        assert AppConfig.from_env().firma_clave_keys == ()
