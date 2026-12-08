from __future__ import annotations

import pytest

from src.application.emision.dtos.liquidacion.upsert_liquidacion_dto import UpsertLiquidacionInput
from src.application.emision.ports.documento_repository import DocumentoFiltros
from src.domain.emision.value_objects.contacto import EstadoSri
from src.infrastructure.persistence.db.pg_liquidacion_repository import PgLiquidacionRepository
from tests.helpers.emision_fixtures import liquidacion_payload
from tests.unit.application.test_liquidacion_reembolsos import con_reembolsos

pytestmark = pytest.mark.integration
CLAVE = "4" * 49


@pytest.fixture
def repo(pg):
    repo = PgLiquidacionRepository(pg.config)
    repo.id_empresa = pg.id_empresa
    return repo


def _liq(repo, payload=None, **kw):
    return UpsertLiquidacionInput.from_payload(payload or liquidacion_payload(**kw), empresa=repo.id_empresa).to_domain(CLAVE)


def test_upsert_y_lectura_completa(repo) -> None:
    guardada, creada = repo.upsert(_liq(repo))
    assert creada is True and guardada.id is not None
    leida = repo.obtener(clave_acceso=CLAVE)
    assert leida.razon_social_proveedor == "Proveedor Pérez" and leida.correo_proveedor.valor == "proveedor@example.com"
    assert leida.detalles[0].impuestos[0].valor.valor == 1.5 and leida.detalles[0].detalles_adicionales[0].nombre == "Color"
    assert leida.pagos[0].total.valor == 11.5 and leida.info_adicional[0].valor == "Gracias" and leida.reembolsos == []


def test_reembolsos_se_guardan_y_se_reemplazan(repo) -> None:
    repo.upsert(_liq(repo, con_reembolsos()))
    leida = repo.obtener(clave_acceso=CLAVE)
    assert leida.cod_doc_reembolso == 41 and len(leida.reembolsos) == 1
    r = leida.reembolsos[0]
    assert (r.secuencial_reembolso, r.num_autorizacion_reembolso) == ("000000123", "1" * 37)
    assert r.impuestos[0].impuesto.valor == 3 and str(leida.total_base_reembolso()) == "20.0"

    otro = con_reembolsos()
    otro["reembolsos"][0]["secuencial_reembolso"] = "000000999"
    repo.upsert(_liq(repo, otro))
    assert repo.obtener(clave_acceso=CLAVE).reembolsos[0].secuencial_reembolso == "000000999"
    repo.eliminar(clave_acceso=CLAVE)  # borra tambien los reembolsos sin violar FKs
    assert repo.obtener(clave_acceso=CLAVE) is None


def test_estado_reporte_y_totales(repo) -> None:
    liq, _ = repo.upsert(_liq(repo, estado_consolidacion="P"))
    liq.estado_sri = EstadoSri("AUTORIZADO")
    repo.actualizar_estado(liq)
    assert len(repo.listar_por_estado(repo.id_empresa, estados=("AUTORIZADO",), estado_consolidacion="P")) == 1

    filtros = DocumentoFiltros(empresas=(repo.id_empresa,), emitido_a="proveedor")
    [fila] = repo.reporte(filtros)
    assert (fila["numero"], fila["emitido_a"], fila["id_proveedor"], fila["total"]) == (
        "001-002-000000004", "Proveedor Pérez", "0102030405", 11.5,
    )
    assert "id_comprador" not in fila.valores
    t = repo.totales(filtros)
    assert (t["tot_sub_15"], t["tot_iva"], t["tot"]) == (10.0, 1.5, 11.5)
    assert repo.contar(DocumentoFiltros(empresas=(repo.id_empresa,), emitido_a="zzz")) == 0
