"""Un archivo de firma .p12 real (autofirmado) para las pruebas que validan la contraseña y el vencimiento."""
from __future__ import annotations

import base64
from datetime import datetime, timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

CLAVE_FIRMA = "clave-de-prueba-123"


def generar_p12(clave: str = CLAVE_FIRMA, vence: datetime | None = None) -> bytes:
    vence = vence or datetime(2030, 1, 1, tzinfo=timezone.utc)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    nombre = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "FIRMA DE PRUEBA")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(nombre).issuer_name(nombre).public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime(2020, 1, 1, tzinfo=timezone.utc)).not_valid_after(vence)
        .sign(key, hashes.SHA256())
    )
    return pkcs12.serialize_key_and_certificates(
        b"f", key, cert, None, serialization.BestAvailableEncryption(clave.encode())
    )


def generar_p12_b64(clave: str = CLAVE_FIRMA, vence: datetime | None = None) -> str:
    return base64.b64encode(generar_p12(clave, vence)).decode()
