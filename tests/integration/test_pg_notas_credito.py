from __future__ import annotations

import pytest

from src.application.emision.dtos.nota_credito.upsert_nota_credito_dto import UpsertNotaCreditoInput
from src.application.emision.ports.documento_repository import DocumentoFiltros
from src.domain.emision.value_objects.contacto import EstadoSri
from src.domain.errors.domain_errors import EntityNotFoundError
from src.infrastructure.persistence.db.pg_nota_credito_repository import PgNotaCreditoRepository
from tests.helpers.emision_fixtures import nota_credito_payload

pytestmark = pytest.mark.integration
CLAVE = "2" * 49


@pytest.fixture
def repo(pg):
    repo = PgNotaCreditoRepository(pg.config)
    repo.id_empresa = pg.id_empresa
    return repo


def _nota(repo, **kw):
    return UpsertNotaCreditoInput.from_payload(nota_credito_payload(**kw), empresa=repo.id_empresa).to_domain(CLAVE)


def test_upsert_obtener_y_reemplazo_de_hijos(repo) -> None:
    guardada, creada = repo.upsert(_nota(repo))
    assert creada is True and guardada.id is not None
    leida = repo.obtener(clave_acceso=CLAVE)
    assert leida.motivo == "Devolución de mercadería" and str(leida.num_doc_modificado.valor) == "001-002-000000015"
    d = leida.detalles[0]
    assert (d.codigo_principal, d.codigo_auxiliar) == ("PROD-1", "AUX-1")
    assert d.impuestos[0].valor.valor == 1.5 and d.detalles_adicionales[0].nombre == "Color"
    assert leida.info_adicional[0].valor == "Gracias"

    otra = _nota(repo)
    otra.detalles = []
    again, creada = repo.upsert(otra)
    assert creada is False and again.id == guardada.id and again.detalles == []


def test_actualizar_estado_y_conservar_xml_al_recibir_de_nuevo(repo) -> None:
    n, _ = repo.upsert(_nota(repo))
    n.estado_sri = EstadoSri("AUTORIZADO")
    n.xml_autorizado = "/nc_aut.xml"
    n.mensaje_sri = "OK"
    repo.actualizar_estado(n)
    repo.upsert(_nota(repo))
    leida = repo.obtener(clave_acceso=CLAVE)
    assert leida.estado_sri.valor == "PENDIENTE" and (leida.xml_autorizado, leida.mensaje_sri) == ("/nc_aut.xml", "OK")


def test_listar_por_estado_y_alcance(repo) -> None:
    repo.upsert(_nota(repo, estado_consolidacion="P"))
    assert len(repo.listar_por_estado(repo.id_empresa, estados=("PENDIENTE",))) == 1
    assert repo.listar_por_estado(repo.id_empresa, estados=("AUTORIZADO",)) == []
    assert len(repo.listar_por_estado(repo.id_empresa, estado_consolidacion="P")) == 1
    assert repo.obtener(clave_acceso=CLAVE, empresas=(repo.id_empresa + 999,)) is None


def test_reporte_contar_totales_y_eliminar(repo) -> None:
    repo.upsert(_nota(repo))
    filtros = DocumentoFiltros(empresas=(repo.id_empresa,))
    [fila] = repo.reporte(filtros)
    assert (fila["ambiente"], fila["numero"], fila["fecha_emision"]) == ("PRUEBAS", "001-002-000000007", "10-01-2025")
    assert (fila["sub_15"], fila["iva"], fila["total"]) == (10.0, 1.5, 11.5)
    assert repo.contar(filtros) == 1
    t = repo.totales(filtros)
    assert (t["tot_sub_15"], t["tot_iva"], t["tot"]) == (10.0, 1.5, 11.5)
    assert repo.contar(DocumentoFiltros(empresas=(repo.id_empresa,), emitido_a="zzz")) == 0

    repo.eliminar(clave_acceso=CLAVE)
    assert repo.obtener(clave_acceso=CLAVE) is None
    with pytest.raises(EntityNotFoundError):
        repo.eliminar(clave_acceso=CLAVE)
