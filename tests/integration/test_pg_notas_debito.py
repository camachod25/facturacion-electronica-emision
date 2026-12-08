from __future__ import annotations

import pytest

from src.application.emision.dtos.nota_debito.upsert_nota_debito_dto import UpsertNotaDebitoInput
from src.application.emision.ports.documento_repository import DocumentoFiltros
from src.domain.emision.value_objects.contacto import EstadoSri
from src.infrastructure.persistence.db.pg_nota_debito_repository import PgNotaDebitoRepository
from tests.helpers.emision_fixtures import nota_debito_payload

pytestmark = pytest.mark.integration
CLAVE = "3" * 49


@pytest.fixture
def repo(pg):
    repo = PgNotaDebitoRepository(pg.config)
    repo.id_empresa = pg.id_empresa
    return repo


def _nota(repo, **kw):
    return UpsertNotaDebitoInput.from_payload(nota_debito_payload(**kw), empresa=repo.id_empresa).to_domain(CLAVE)


def test_upsert_obtener_y_reemplazo_de_hijos(repo) -> None:
    guardada, creada = repo.upsert(_nota(repo))
    assert creada is True and guardada.id is not None
    leida = repo.obtener(clave_acceso=CLAVE)
    assert leida.motivo == "Intereses de mora"  # motivo general = razon del primer motivo
    assert leida.impuestos[0].valor.valor == 1.5 and leida.motivos[0].valor.valor == 10
    assert leida.pagos[0].total.valor == 11.5 and leida.info_adicional[0].valor == "Gracias"

    otra = _nota(repo)
    otra.motivos, otra.pagos = [], []
    again, creada = repo.upsert(otra)
    assert creada is False and again.id == guardada.id and again.motivos == [] and again.pagos == []


def test_estado_y_listado(repo) -> None:
    n, _ = repo.upsert(_nota(repo, estado_consolidacion="P"))
    n.estado_sri = EstadoSri("AUTORIZADO")
    n.xml_autorizado = "/nd_aut.xml"
    repo.actualizar_estado(n)
    assert len(repo.listar_por_estado(repo.id_empresa, estados=("AUTORIZADO",))) == 1
    assert repo.listar_por_estado(repo.id_empresa, estados=("PENDIENTE",)) == []
    assert len(repo.listar_por_estado(repo.id_empresa, estado_consolidacion="P")) == 1
    repo.upsert(_nota(repo))
    assert repo.obtener(clave_acceso=CLAVE).xml_autorizado == "/nd_aut.xml"


def test_reporte_totales_y_eliminar(repo) -> None:
    repo.upsert(_nota(repo))
    filtros = DocumentoFiltros(empresas=(repo.id_empresa,))
    [fila] = repo.reporte(filtros)
    assert list(fila.valores)[-3:] == ["total_sin_impuestos", "total_impuestos", "total"]
    assert (fila["numero"], fila["fecha_emision"], fila["total_sin_impuestos"], fila["total_impuestos"], fila["total"]) == (
        "001-002-000000003", "15-01-2025", 10.0, 1.5, 11.5,
    )
    assert repo.contar(filtros) == 1
    t = repo.totales(filtros)
    assert (t["tot_base"], t["tot_impuestos"], t["tot"]) == (10.0, 1.5, 11.5)
    repo.eliminar(clave_acceso=CLAVE)
    assert repo.obtener(clave_acceso=CLAVE) is None
