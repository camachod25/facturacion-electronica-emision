"""Cada ON CONFLICT (cols) del codigo debe tener una restriccion UNIQUE/PK equivalente en el esquema.

Sin ella PostgreSQL falla con "there is no unique or exclusion constraint matching the ON CONFLICT specification".
"""
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[3]
DDL = (RAIZ / "db" / "esquema_emision.sql").read_text(encoding="utf-8")
REPOS = sorted((RAIZ / "src" / "infrastructure" / "persistence" / "db").glob("pg_*.py"))


def _columnas(texto: str) -> frozenset[str]:
    return frozenset(c.strip() for c in texto.split(","))


def _restricciones() -> dict[str, set[frozenset[str]]]:
    """tabla -> conjuntos de columnas cubiertos por UNIQUE o PRIMARY KEY en el DDL."""
    por_tabla: dict[str, set[frozenset[str]]] = {}
    patron = re.compile(
        r"ALTER TABLE ONLY public\.(\w+)\s+ADD CONSTRAINT \w+ (?:UNIQUE|PRIMARY KEY) \(([^)]*)\)", re.S
    )
    for tabla, cols in patron.findall(DDL):
        por_tabla.setdefault(tabla, set()).add(_columnas(cols))
    patron_idx = re.compile(r"CREATE UNIQUE INDEX \w+ ON public\.(\w+) USING \w+ \(([^)]*)\)")
    for tabla, cols in patron_idx.findall(DDL):
        por_tabla.setdefault(tabla, set()).add(_columnas(cols))
    return por_tabla


def _on_conflicts() -> list[tuple[str, str, frozenset[str]]]:
    encontrados = []
    patron = re.compile(r"INSERT INTO (\w+)(?:(?!INSERT INTO).)*?ON CONFLICT \(([^)]*)\)", re.S)
    for repo in REPOS:
        for tabla, cols in patron.findall(repo.read_text(encoding="utf-8")):
            if "{" in cols:  # catalogos: clave primaria dinamica
                continue
            encontrados.append((repo.name, tabla, _columnas(cols)))
    return encontrados


@pytest.mark.parametrize("repo,tabla,columnas", _on_conflicts())
def test_on_conflict_tiene_restriccion_unica(repo, tabla, columnas):
    restricciones = _restricciones().get(tabla, set())
    assert columnas in restricciones, (
        f"{repo}: ON CONFLICT ({', '.join(sorted(columnas))}) en {tabla} sin UNIQUE/PK equivalente en el esquema "
        f"(restricciones: {[sorted(c) for c in restricciones]})"
    )
