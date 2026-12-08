from __future__ import annotations

import pytest

from src.application.empresas.dtos.get_empresas_dto import GetEmpresaInput
from src.application.empresas.dtos.list_empresas_dto import ListEmpresasInput
from src.application.empresas.dtos.upsert_empresas_dto import UpsertEmpresaInput
from src.application.empresas.use_cases.get_empresa import GetEmpresaUseCase
from src.application.empresas.use_cases.list_empresas import ListEmpresasUseCase
from src.application.empresas.use_cases.upsert_empresa import UpsertEmpresaUseCase
from src.application.establecimientos.dtos.get_establecimientos_dto import GetEstablecimientoInput
from src.application.establecimientos.dtos.list_establecimientos_dto import ListEstablecimientosInput
from src.application.establecimientos.dtos.upsert_establecimientos_dto import (
    UpsertEstablecimientoInput,
)
from src.application.establecimientos.use_cases.get_establecimiento import GetEstablecimientoUseCase
from src.application.establecimientos.use_cases.list_establecimientos import ListEstablecimientosUseCase
from src.application.establecimientos.use_cases.upsert_establecimiento import (
    UpsertEstablecimientoUseCase,
)
from src.application.puntos_emision.dtos.list_puntos_emision_dto import ListPuntosEmisionInput
from src.application.puntos_emision.dtos.upsert_puntos_emision_dto import (
    UpsertPuntoEmisionInput,
)
from src.application.puntos_emision.use_cases.list_puntos_emision import (
    ListPuntosEmisionUseCase,
)
from src.application.puntos_emision.use_cases.upsert_punto_emision import (
    UpsertPuntoEmisionUseCase,
)
from src.infrastructure.persistence.in_memory.in_memory_emision_repository import InMemoryConsultaDocumentosEmitidos
from src.infrastructure.persistence.in_memory.in_memory_repository import (
    InMemoryEmpresasRepository,
    InMemoryEstablecimientosRepository,
    InMemoryPuntosEmisionRepository,
)


@pytest.mark.unit
def test_empresas_upsert_actualiza_por_ruc() -> None:
    repo = InMemoryEmpresasRepository()
    uc = UpsertEmpresaUseCase(repository=repo)

    created = uc.execute(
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
    assert created.is_success is True
    assert created.value is not None
    assert created.value.upserted is True

    updated = uc.execute(
        UpsertEmpresaInput(
            id=None,
            ruc="1790011674001",
            razon_social="Empresa Uno SA Actualizada",
            direccion_matriz="Guayaquil",
            firma_elec="/certs/uno_v2.p12",
            logo="/logos/uno_v2.png",
            telefono="033333333",
            correo="empresa1@example.com",
            nombre_comercial="Empresa Uno",
            contribuyente_especial="123",
            obligado_contabilidad="SI",
            contribuyente_rimpe="RIMPE",
            agente_retencion=1,
            gran_contribuyente="NO",
        )
    )
    assert updated.is_success is True
    assert updated.value is not None
    assert updated.value.upserted is False
    assert updated.value.razon_social == "Empresa Uno SA Actualizada"


def _empresa_input(**kw) -> UpsertEmpresaInput:
    datos = dict(
        id=None, ruc="1790011674001", razon_social="Empresa Uno SA", direccion_matriz="Quito",
        firma_elec="/certs/uno.p12", logo="/logos/uno.png",
    )
    datos.update(kw)
    return UpsertEmpresaInput(**datos)


@pytest.mark.unit
def test_empresas_regimen_se_devuelve_en_get_y_list() -> None:
    repo = InMemoryEmpresasRepository()
    uc = UpsertEmpresaUseCase(repository=repo)

    creada = uc.execute(_empresa_input(regimen="Negocio Popular")).unwrap()
    assert creada.regimen == "Negocio Popular"

    assert GetEmpresaUseCase(repository=repo).execute(GetEmpresaInput(id=creada.id)).unwrap().regimen == "Negocio Popular"
    [item] = ListEmpresasUseCase(repository=repo).execute(ListEmpresasInput()).unwrap().items
    assert item.regimen == "Negocio Popular"


@pytest.mark.unit
def test_empresas_regimen_en_blanco_queda_none() -> None:
    uc = UpsertEmpresaUseCase(repository=InMemoryEmpresasRepository())
    assert uc.execute(_empresa_input(regimen="   ")).unwrap().regimen is None


@pytest.mark.unit
def test_empresas_actualizar_con_regimen_none_lo_limpia_como_los_demas_opcionales() -> None:
    repo = InMemoryEmpresasRepository()
    uc = UpsertEmpresaUseCase(repository=repo)
    uc.execute(_empresa_input(regimen="Negocio Popular", nombre_comercial="Uno"))

    actualizada = uc.execute(_empresa_input(regimen=None, nombre_comercial=None)).unwrap()

    assert actualizada.upserted is False
    assert actualizada.regimen is None and actualizada.nombre_comercial is None
    assert repo.obtener(ruc="1790011674001").regimen is None


@pytest.mark.unit
def test_establecimientos_upsert_actualiza_por_clave_natural() -> None:
    repo = InMemoryEstablecimientosRepository()
    uc = UpsertEstablecimientoUseCase(
        repository=repo, puntos=InMemoryPuntosEmisionRepository(), documentos=InMemoryConsultaDocumentosEmitidos()
    )

    created = uc.execute(
        UpsertEstablecimientoInput(
            id=None,
            id_empresa=1,
            establecimiento="001",
            alias="Matriz",
            direccion="Centro",
        )
    )
    assert created.is_success is True
    assert created.value is not None
    assert created.value.upserted is True

    updated = uc.execute(
        UpsertEstablecimientoInput(
            id=None,
            id_empresa=1,
            establecimiento="001",
            alias="Matriz Norte",
            direccion="Norte",
        )
    )
    assert updated.is_success is True
    assert updated.value is not None
    assert updated.value.upserted is False
    assert updated.value.alias == "Matriz Norte"


@pytest.mark.unit
def test_puntos_emision_use_cases_upsert_y_listar() -> None:
    repo = InMemoryPuntosEmisionRepository()
    upsert_uc = UpsertPuntoEmisionUseCase(
        repository=repo, establecimientos=InMemoryEstablecimientosRepository(), documentos=InMemoryConsultaDocumentosEmitidos()
    )
    list_uc = ListPuntosEmisionUseCase(repository=repo)

    created = upsert_uc.execute(
        UpsertPuntoEmisionInput(
            id=None,
            id_establecimiento=1,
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
    assert created.is_success is True
    assert created.value is not None
    assert created.value.upserted is True

    listed = list_uc.execute(ListPuntosEmisionInput(page=1, activo=True, ambiente=1))
    assert listed.is_success is True
    assert listed.value is not None
    assert listed.value.total == 1
    assert listed.value.items[0].punto_emision == "001"


@pytest.mark.unit
def test_establecimientos_crud_crea_activo_por_defecto_y_lo_lee_y_lista() -> None:
    repo = InMemoryEstablecimientosRepository()
    uc = UpsertEstablecimientoUseCase(
        repository=repo, puntos=InMemoryPuntosEmisionRepository(), documentos=InMemoryConsultaDocumentosEmitidos()
    )

    creado = uc.execute(
        UpsertEstablecimientoInput(
            id=None, id_empresa=1, establecimiento="001", alias="Matriz", direccion="Centro"
        )
    )
    assert creado.value is not None
    assert creado.value.activo is True

    inactivo = uc.execute(
        UpsertEstablecimientoInput(
            id=None,
            id_empresa=1,
            establecimiento="002",
            alias="Sucursal",
            direccion="Norte",
            activo=False,
        )
    )
    assert inactivo.value is not None
    assert inactivo.value.activo is False

    leido = GetEstablecimientoUseCase(repository=repo).execute(
        GetEstablecimientoInput(id_empresa=1, establecimiento="002")
    )
    assert leido.value is not None
    assert leido.value.activo is False

    listado = ListEstablecimientosUseCase(repository=repo).execute(ListEstablecimientosInput(page=1))
    assert listado.value is not None
    assert {i.establecimiento: i.activo for i in listado.value.items} == {"001": True, "002": False}


def _punto(ambiente: int, codigo: str = "001", id: int | None = None) -> UpsertPuntoEmisionInput:
    return UpsertPuntoEmisionInput(
        id=id,
        id_establecimiento=1,
        punto_emision=codigo,
        factura=0,
        nota_deb=0,
        nota_cred=0,
        comp_ret=0,
        liq_com=0,
        guia_rem=0,
        activo=True,
        ambiente=ambiente,
    )


@pytest.mark.unit
def test_punto_emision_mismo_codigo_en_pruebas_y_produccion_crea_dos_filas() -> None:
    repo = InMemoryPuntosEmisionRepository()
    uc = UpsertPuntoEmisionUseCase(
        repository=repo, establecimientos=InMemoryEstablecimientosRepository(), documentos=InMemoryConsultaDocumentosEmitidos()
    )

    pruebas = uc.execute(_punto(ambiente=1))
    produccion = uc.execute(_punto(ambiente=2))

    assert pruebas.value is not None and pruebas.value.upserted is True
    assert produccion.value is not None and produccion.value.upserted is True
    assert pruebas.value.id != produccion.value.id
    assert repo.contar(id_establecimiento=1) == 2


@pytest.mark.unit
def test_punto_emision_mismo_estab_codigo_ambiente_con_otro_id_es_error_de_validacion() -> None:
    repo = InMemoryPuntosEmisionRepository()
    uc = UpsertPuntoEmisionUseCase(
        repository=repo, establecimientos=InMemoryEstablecimientosRepository(), documentos=InMemoryConsultaDocumentosEmitidos()
    )
    assert uc.execute(_punto(ambiente=1)).is_success is True

    duplicado = uc.execute(_punto(ambiente=1, id=99))

    assert duplicado.is_success is False
    assert "ya existe" in duplicado.error.message.lower()
    assert repo.contar(id_establecimiento=1) == 1


@pytest.mark.unit
def test_puntos_emision_codigos_distintos_conviven_en_el_mismo_establecimiento_y_ambiente() -> None:
    repo = InMemoryPuntosEmisionRepository()
    uc = UpsertPuntoEmisionUseCase(
        repository=repo, establecimientos=InMemoryEstablecimientosRepository(), documentos=InMemoryConsultaDocumentosEmitidos()
    )

    assert uc.execute(_punto(ambiente=1, codigo="001")).is_success is True
    assert uc.execute(_punto(ambiente=1, codigo="002")).is_success is True
    assert repo.contar(id_establecimiento=1) == 2
