from __future__ import annotations

import pytest

from src.application.empresas.dtos.upsert_empresas_dto import UpsertEmpresaInput
from src.application.empresas.use_cases.upsert_empresa import UpsertEmpresaUseCase
from src.application.establecimientos.dtos.upsert_establecimientos_dto import (
    UpsertEstablecimientoInput,
)
from src.application.establecimientos.use_cases.upsert_establecimiento import (
    UpsertEstablecimientoUseCase,
)
from src.application.puntos_emision.dtos.get_puntos_emision_dto import GetPuntoEmisionInput
from src.application.puntos_emision.dtos.upsert_puntos_emision_dto import (
    UpsertPuntoEmisionInput,
)
from src.application.puntos_emision.use_cases.get_punto_emision import GetPuntoEmisionUseCase
from src.application.puntos_emision.use_cases.upsert_punto_emision import (
    UpsertPuntoEmisionUseCase,
)
from src.infrastructure.persistence.in_memory.in_memory_emision_repository import InMemoryConsultaDocumentosEmitidos
from src.infrastructure.persistence.in_memory.in_memory_repository import (
    InMemoryEmpresasRepository,
    InMemoryEstablecimientosRepository,
    InMemoryPuntosEmisionRepository,
)


@pytest.mark.acceptance
def test_flujo_configuracion_empresa_establecimiento_punto() -> None:
    empresas_repo = InMemoryEmpresasRepository()
    estabs_repo = InMemoryEstablecimientosRepository()
    ptos_repo = InMemoryPuntosEmisionRepository()

    empresa = UpsertEmpresaUseCase(empresas_repo).execute(
        UpsertEmpresaInput(
            id=None,
            ruc="1790011674001",
            razon_social="Empresa Uno SA",
            direccion_matriz="Quito",
            firma_elec="/certs/uno.p12",
            logo="/logos/uno.png",
            telefono="022222222",
            correo="empresa1@example.com",
            nombre_comercial="Empresa Uno",
            contribuyente_especial="123",
            obligado_contabilidad="SI",
            contribuyente_rimpe="RIMPE",
            agente_retencion=1,
            gran_contribuyente="NO",
        )
    )
    assert empresa.is_success is True
    assert empresa.value is not None

    estab = UpsertEstablecimientoUseCase(estabs_repo, ptos_repo, InMemoryConsultaDocumentosEmitidos()).execute(
        UpsertEstablecimientoInput(
            id=None,
            id_empresa=empresa.value.id,
            establecimiento="001",
            alias="Matriz",
            direccion="Centro",
        )
    )
    assert estab.is_success is True
    assert estab.value is not None

    punto = UpsertPuntoEmisionUseCase(ptos_repo, estabs_repo, InMemoryConsultaDocumentosEmitidos()).execute(
        UpsertPuntoEmisionInput(
            id=None,
            id_establecimiento=estab.value.id,
            punto_emision="001",
            factura=1,
            nota_deb=2,
            nota_cred=3,
            comp_ret=4,
            liq_com=5,
            guia_rem=6,
            activo=True,
            ambiente=1,
            info_adicional="Caja principal",
        )
    )
    assert punto.is_success is True
    assert punto.value is not None

    got = GetPuntoEmisionUseCase(ptos_repo).execute(
        GetPuntoEmisionInput(
            id_establecimiento=estab.value.id,
            punto_emision="001",
        )
    )
    assert got.is_success is True
    assert got.value is not None
    assert got.value.info_adicional == "Caja principal"
