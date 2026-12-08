from __future__ import annotations

import pytest

from src.application.emision.dtos.guia_remision.upsert_guia_remision_dto import UpsertGuiaRemisionInput
from src.application.emision.ports.documento_repository import DocumentoFiltros
from src.domain.emision.value_objects.contacto import EstadoSri
from src.infrastructure.persistence.db.pg_guia_remision_repository import PgGuiaRemisionRepository
from src.infrastructure.adapters.generators.sri_clave_acceso import SRIClaveAcceso
from tests.helpers.emision_fixtures import guia_remision_payload

pytestmark = pytest.mark.integration


@pytest.fixture
def repo(pg):
    repo = PgGuiaRemisionRepository(pg.config)
    repo.id_empresa = pg.id_empresa
    return repo


def _guia(repo, **kw):
    dto = UpsertGuiaRemisionInput.from_payload(guia_remision_payload(**kw), empresa=repo.id_empresa)
    borrador = dto.to_domain("0" * 49)
    clave = SRIClaveAcceso().generate(
        borrador.fecha_emision, borrador.cod_doc.valor, "1790011674001", 1, "001", "002", borrador.secuencial.valor, 1
    )
    return dto.to_domain(clave)


def test_upsert_lectura_completa_y_fecha_de_emision_desde_la_clave(repo) -> None:
    guardada, creada = repo.upsert(_guia(repo))
    assert creada is True and guardada.id is not None
    leida = repo.obtener(id=guardada.id)
    assert str(leida.fecha_emision) == "2025-01-12"  # la guia no la guarda: sale de la clave de acceso
    assert (leida.placa.valor, leida.ruc_transportista.valor, leida.dir_partida) == ("ABC1234", "0102030405", "Bodega Central, Quito")
    d = leida.destinatarios[0]
    assert d.id_destinatario.valor == "0999999999"  # la columna se amplio a varchar(20) (migracion 002)
    assert d.num_doc_sustento.valor == "001-002-000000015" and d.num_aut_doc_sustento.valor == "1" * 49
    assert d.detalles[0].cantidad.valor == 3 and d.detalles[0].detalles_adicionales[0].valor == "L-9"
    assert leida.info_adicional[0].valor == "Gracias"


def test_reemplazo_y_eliminacion_sin_violar_fks(repo) -> None:
    guia = _guia(repo)
    repo.upsert(guia)
    otra = _guia(repo)
    otra.destinatarios = otra.destinatarios[:0]
    repo.upsert(otra)
    assert repo.obtener(clave_acceso=guia.clave_acceso.valor).destinatarios == []
    repo.upsert(guia)
    repo.eliminar(clave_acceso=guia.clave_acceso.valor)
    assert repo.obtener(clave_acceso=guia.clave_acceso.valor) is None


def test_estado_reporte_filtro_por_destinatario_y_totales_vacios(repo) -> None:
    g, _ = repo.upsert(_guia(repo, estado_consolidacion="P"))
    g.estado_sri = EstadoSri("AUTORIZADO")
    repo.actualizar_estado(g)
    assert len(repo.listar_por_estado(repo.id_empresa, estados=("AUTORIZADO",), estado_consolidacion="P")) == 1

    filtros = DocumentoFiltros(empresas=(repo.id_empresa,), emitido_a="cliente")
    [fila] = repo.reporte(filtros)
    assert (fila["numero"], fila["destinatario"], fila["ruc_transportista"], fila["fecha_ini_transporte"]) == (
        "001-002-000000006", "Cliente Final", "0102030405", "12-01-2025",
    )
    assert "fecha_emision" not in fila.valores
    assert repo.contar(filtros) == 1
    assert repo.contar(DocumentoFiltros(empresas=(repo.id_empresa,), emitido_a="zzz")) == 0
    assert repo.totales(filtros).valores == {}
    assert repo.contar(DocumentoFiltros(empresas=(repo.id_empresa,), fecha_desde=None)) == 1
