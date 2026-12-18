"""Vuelve a cifrar las claves de firma guardadas con la primera llave de FIRMA_CLAVE_KEY.

Uso, al cambiar la llave:
  1. FIRMA_CLAVE_KEY=<nueva>,<vieja> y reiniciar la API y los workers.
  2. python -m src.composition.rotar_claves_firma
  3. Quitar la vieja de FIRMA_CLAVE_KEY y reiniciar.

Solo imprime conteos: nunca RUC, claves ni tokens.
"""
from __future__ import annotations

import sys

from src.application.empresas.ports.cifrador_claves import ClaveNoDescifrableError
from src.application.empresas.ports.empresas_repository import EmpresasRepository
from src.composition.config import get_config
from src.infrastructure.adapters.cifrado.fernet_cifrador import FernetCifradorClaves
from src.infrastructure.persistence.db.pg_repository import PgConnectionConfig, PgEmpresasRepository

_POR_PAGINA = 100


def rotar_claves(repository: EmpresasRepository, cifrador: FernetCifradorClaves) -> tuple[int, int, int]:
    """Devuelve (rotadas, fallidas, omitidas).

    Una clave que no se puede descifrar es fallida y no se toca. Una que cambio mientras corria la rotacion (la
    empresa volvio a subir su firma) se omite: ya esta cifrada con la llave actual o fue borrada.
    """
    con_clave: list[tuple[int, str]] = []
    pagina = 1
    while True:
        empresas = repository.listar(page=pagina, limit=_POR_PAGINA)
        con_clave.extend((e.id, e.firma_clave_cifrada) for e in empresas if e.firma_clave_cifrada is not None)
        if len(empresas) < _POR_PAGINA:
            break
        pagina += 1

    rotadas = fallidas = omitidas = 0
    for id_empresa, token in con_clave:
        try:
            nuevo = cifrador.rotar(token)
        except ClaveNoDescifrableError:
            fallidas += 1
            continue
        if repository.reemplazar_clave_firma(id_empresa, token, nuevo):
            rotadas += 1
        else:
            omitidas += 1
    return rotadas, fallidas, omitidas


def _cargar() -> tuple[EmpresasRepository, tuple[str, ...]]:
    config = get_config()
    if config.persistence not in {"postgres", "postgresql", "pg"}:
        raise SystemExit("rotar_claves_firma solo tiene sentido con PERSISTENCE=pg.")
    repository = PgEmpresasRepository(PgConnectionConfig(
        host=config.db_host, port=config.db_port, dbname=config.db_name,
        user=config.db_user, password=config.db_password,
    ))
    return repository, config.firma_clave_keys


def main() -> int:
    repository, llaves = _cargar()
    if not llaves:
        print("FIRMA_CLAVE_KEY no está configurada.", file=sys.stderr)
        return 2
    rotadas, fallidas, omitidas = rotar_claves(repository, FernetCifradorClaves(llaves))
    print(f"{rotadas} rotada(s), {fallidas} fallida(s), {omitidas} omitida(s) por cambiar durante la rotación.")
    if fallidas:
        print("Las fallidas no se descifran con ninguna llave: esas empresas deben volver a subir la firma.",
              file=sys.stderr)
    return 1 if fallidas else 0


if __name__ == "__main__":
    sys.exit(main())
