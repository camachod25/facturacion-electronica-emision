from __future__ import annotations

from typing import Sequence

from cryptography.fernet import Fernet, InvalidToken, MultiFernet

from src.application.empresas.ports.cifrador_claves import CifradorClaves, ClaveNoDescifrableError


class FernetCifradorClaves(CifradorClaves):
    """Cifra con la primera llave y descifra con cualquiera de ellas (MultiFernet), para poder rotarlas."""

    def __init__(self, llaves: Sequence[str]) -> None:
        try:
            fernets = [Fernet(llave.encode("ascii")) for llave in llaves]
        except Exception:
            # Sin el texto original: podria repetir la llave.
            raise ValueError("FIRMA_CLAVE_KEY no contiene llaves Fernet válidas") from None
        if not fernets:
            raise ValueError("FIRMA_CLAVE_KEY no contiene llaves Fernet válidas")
        self._fernet = MultiFernet(fernets)

    @property
    def habilitado(self) -> bool:
        return True

    def cifrar(self, texto: str) -> str:
        return self._fernet.encrypt(texto.encode("utf-8")).decode("ascii")

    def descifrar(self, token: str) -> str:
        try:
            return self._fernet.decrypt(token.encode("ascii")).decode("utf-8")
        except (InvalidToken, UnicodeError, ValueError, TypeError, AttributeError):
            raise ClaveNoDescifrableError() from None

    def rotar(self, token: str) -> str:
        """Vuelve a cifrar el token con la primera llave (lo descifra con cualquiera)."""
        try:
            return self._fernet.rotate(token.encode("ascii")).decode("ascii")
        except (InvalidToken, UnicodeError, ValueError, TypeError, AttributeError):
            raise ClaveNoDescifrableError() from None
