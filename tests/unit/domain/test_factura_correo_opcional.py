"""El correo del comprador de la factura es opcional (los demas tipos, en test_correo_opcional_todos_los_tipos)."""
from __future__ import annotations

import pytest

from src.application.emision.dtos.factura.upsert_factura_dto import UpsertFacturaInput
from src.domain.errors.domain_errors import DomainValidationError
from src.application.emision.dtos.guia_remision.upsert_guia_remision_dto import UpsertGuiaRemisionInput
from src.application.emision.dtos.liquidacion.upsert_liquidacion_dto import UpsertLiquidacionInput
from src.application.emision.dtos.nota_credito.upsert_nota_credito_dto import UpsertNotaCreditoInput
from src.application.emision.dtos.nota_debito.upsert_nota_debito_dto import UpsertNotaDebitoInput
from src.application.emision.dtos.retencion.upsert_retencion_dto import UpsertRetencionInput
from src.infrastructure.persistence.db.pg_emision_repository import PgEmisionRepository
from src.infrastructure.persistence.db.pg_guia_remision_repository import PgGuiaRemisionRepository
from src.infrastructure.persistence.db.pg_liquidacion_repository import PgLiquidacionRepository
from src.infrastructure.persistence.db.pg_nota_credito_repository import PgNotaCreditoRepository
from src.infrastructure.persistence.db.pg_nota_debito_repository import PgNotaDebitoRepository
from src.infrastructure.persistence.db.pg_retencion_repository import PgRetencionRepository
from src.infrastructure.persistence.db.pg_repository import PgConnectionConfig
from tests.helpers.emision_fixtures import factura_payload
from tests.helpers.emision_tipos import TIPOS

CLAVE = "0" * 49
HIJOS_VACIOS = {"detalles": [], "impuestos": [], "adicionales": [], "pagos": [], "retenciones": [], "info": []}


def _factura(**cambios):
    return UpsertFacturaInput.from_payload(factura_payload(**cambios), empresa=1).to_domain(CLAVE)


@pytest.mark.unit
class TestEntidadYDto:
    def test_con_correo_valido_queda_igual_que_antes(self) -> None:
        assert _factura().correo_comprador.valor == "maria@example.com"

    @pytest.mark.parametrize("correo", [None, "", "   "])
    def test_la_clave_en_null_o_vacia_deja_la_factura_sin_correo(self, correo) -> None:
        assert _factura(correo_comprador=correo).correo_comprador is None

    def test_la_clave_ausente_deja_la_factura_sin_correo(self) -> None:
        payload = factura_payload()
        del payload["correo_comprador"]

        factura = UpsertFacturaInput.from_payload(payload, empresa=1).to_domain(CLAVE)

        assert factura.correo_comprador is None

    @pytest.mark.parametrize("correo", ["no-es-correo", "a@b", "a b@c.com"])
    def test_un_correo_mal_formado_sigue_siendo_invalido(self, correo) -> None:
        with pytest.raises(DomainValidationError):
            _factura(correo_comprador=correo)

    def test_el_dto_exporta_el_correo_vacio_como_none(self) -> None:
        dto = UpsertFacturaInput.from_payload(factura_payload(correo_comprador=None), empresa=1)

        assert dto.to_payload()["cabecera"]["correo_comprador"] is None


@pytest.mark.unit
class TestRepositorioPg:
    def test_guarda_null_y_lo_lee_como_none(self) -> None:
        repo = PgEmisionRepository(PgConnectionConfig("h", 5432, "d", "u", "p"))
        factura = _factura(correo_comprador=None)

        cabecera = repo._valores_cabecera(factura)
        leida = repo._to_entity({**cabecera, "id": 1}, HIJOS_VACIOS)

        assert cabecera["correo_comprador"] is None and leida.correo_comprador is None

    def test_con_correo_guarda_y_lee_el_texto(self) -> None:
        repo = PgEmisionRepository(PgConnectionConfig("h", 5432, "d", "u", "p"))

        cabecera = repo._valores_cabecera(_factura())
        leida = repo._to_entity({**cabecera, "id": 1}, HIJOS_VACIOS)

        assert cabecera["correo_comprador"] == "maria@example.com" and leida.correo_comprador.valor == "maria@example.com"


_CLASES = {
    "nota_credito": (PgNotaCreditoRepository, UpsertNotaCreditoInput),
    "nota_debito": (PgNotaDebitoRepository, UpsertNotaDebitoInput),
    "retencion": (PgRetencionRepository, UpsertRetencionInput),
    "liquidacion": (PgLiquidacionRepository, UpsertLiquidacionInput),
    "guia_remision": (PgGuiaRemisionRepository, UpsertGuiaRemisionInput),
}


class _HijosVacios(dict):
    def __missing__(self, clave):
        return []


@pytest.mark.unit
class TestRepositoriosPgDeLosOtrosTipos:
    """Guardan NULL y lo leen como None en notas, retencion, liquidacion y guia (el resto del tipo no se toca)."""

    @pytest.mark.parametrize("nombre", ["nota_credito", "nota_debito", "retencion", "liquidacion", "guia_remision"])
    @pytest.mark.parametrize("correo", [None, "maria@example.com"])
    def test_guarda_y_lee_el_correo(self, nombre, correo) -> None:
        tipo = next(t for t in TIPOS if t.nombre == nombre)
        repo_cls, dto_cls = _CLASES[nombre]
        repo = repo_cls(PgConnectionConfig("h", 5432, "d", "u", "p"))
        campo = tipo.campo_correo
        doc = dto_cls.from_payload(tipo.payload(**{campo: correo}), empresa=1).to_domain(CLAVE)

        cabecera = repo._valores_cabecera(doc)
        leida = repo._to_entity({**cabecera, "id": 1}, _HijosVacios())

        assert cabecera[campo] == correo
        assert (getattr(leida, campo).valor if getattr(leida, campo) else None) == correo
