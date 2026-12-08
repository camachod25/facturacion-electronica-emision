from __future__ import annotations

import pytest

from src.application.emision.dtos.retencion.upsert_retencion_dto import UpsertRetencionInput
from src.application.emision.ports.documento_repository import DocumentoFiltros
from src.domain.emision.value_objects.contacto import EstadoSri
from src.infrastructure.persistence.db.pg_retencion_repository import PgRetencionRepository
from tests.helpers.emision_fixtures import retencion_payload
from tests.unit.application.test_retencion_casos_especiales import _con_reembolso

pytestmark = pytest.mark.integration
CLAVE = "5" * 49


@pytest.fixture
def repo(pg):
    repo = PgRetencionRepository(pg.config)
    repo.id_empresa = pg.id_empresa
    return repo


def _ret(repo, payload=None, **kw):
    return UpsertRetencionInput.from_payload(payload or retencion_payload(**kw), empresa=repo.id_empresa).to_domain(CLAVE)


def test_upsert_y_lectura_completa(repo) -> None:
    guardada, creada = repo.upsert(_ret(repo))
    assert creada is True and guardada.id is not None
    leida = repo.obtener(clave_acceso=CLAVE)
    assert (leida.periodo_fiscal.valor, leida.tipo_rel, leida.correo_sujeto_retenido.valor) == (
        "01/2025", "NO", "proveedor@example.com",
    )
    d = leida.docs_sustento[0]
    assert d.num_doc_sustento.valor == "001-001-000000123" and d.num_aut_doc_sustento.valor == "1" * 49
    assert d.impuestos[0].base_imponible.valor == 100 and d.pagos[0].total.valor == 115
    assert [r.valor_retenido.valor for r in d.retenciones] == [1.75, 4.5]
    assert leida.info_adicional[0].valor == "Gracias" and leida.total_retenido() == 6.25


def test_dividendos_banano_y_reembolsos_se_guardan_y_se_reemplazan(repo) -> None:
    payload = _con_reembolso()
    payload["docs_sustento"][0]["retenciones"][0].update(fecha_pago_div="2025-01-10", im_renta_soc=12.5, ejer_fis_ut_div=2024)
    payload["docs_sustento"][0]["retenciones"][1].update(codigo_retencion="341", num_caj_ban=10, prec_caj_ban=2.5)
    repo.upsert(_ret(repo, payload))
    d = repo.obtener(clave_acceso=CLAVE).docs_sustento[0]
    r0, r1 = d.retenciones
    assert (str(r0.fecha_pago_div), r0.im_renta_soc.valor, r0.ejer_fis_ut_div) == ("2025-01-10", 12.5, 2024)
    assert (r1.num_caj_ban, r1.prec_caj_ban.valor) == (10, 2.5)
    assert d.reembolsos[0].impuestos[0].impuesto.valor == 3

    cambiada = _con_reembolso()
    cambiada["docs_sustento"][0]["reembolsos"][0]["secuencial_reembolso"] = "000000777"
    repo.upsert(_ret(repo, cambiada))
    assert repo.obtener(clave_acceso=CLAVE).docs_sustento[0].reembolsos[0].secuencial_reembolso == "000000777"
    repo.eliminar(clave_acceso=CLAVE)  # borra todo el arbol sin violar FKs
    assert repo.obtener(clave_acceso=CLAVE) is None


def test_estado_reporte_y_totales(repo) -> None:
    r, _ = repo.upsert(_ret(repo, estado_consolidacion="P"))
    r.estado_sri = EstadoSri("AUTORIZADO")
    repo.actualizar_estado(r)
    assert len(repo.listar_por_estado(repo.id_empresa, estados=("AUTORIZADO",), estado_consolidacion="P")) == 1

    filtros = DocumentoFiltros(empresas=(repo.id_empresa,))
    [fila] = repo.reporte(filtros)
    assert list(fila.valores) == [
        "ambiente", "ruc", "razon_social", "fecha_emision", "clave_acceso", "estado_sri", "numero", "emitido_a",
        "id_sujeto_retenido", "mensaje_sri", "total_retenido",
    ]
    assert (fila["numero"], fila["total_retenido"], fila["id_sujeto_retenido"]) == ("001-002-000000005", 6.25, "0102030405")
    assert repo.totales(filtros)["total_retenido"] == 6.25
    assert repo.contar(DocumentoFiltros(empresas=(repo.id_empresa,), emitido_a="proveedor")) == 1
