from __future__ import annotations

import pytest

from src.application.emision.ports.consulta_documentos_emitidos import ConsultaDocumentosEmitidos
from src.application.establecimientos.dtos.delete_establecimientos_dto import DeleteEstablecimientoInput
from src.application.establecimientos.dtos.upsert_establecimientos_dto import UpsertEstablecimientoInput
from src.application.establecimientos.use_cases.delete_establecimientos import DeleteEstablecimientosUseCase
from src.application.establecimientos.use_cases.upsert_establecimiento import UpsertEstablecimientoUseCase
from src.application.puntos_emision.dtos.upsert_puntos_emision_dto import UpsertPuntoEmisionInput
from src.application.puntos_emision.use_cases.upsert_punto_emision import UpsertPuntoEmisionUseCase
from src.infrastructure.persistence.in_memory.in_memory_repository import (
    InMemoryEstablecimientosRepository,
    InMemoryPuntosEmisionRepository,
)

EMPRESA = 1


class _Documentos(ConsultaDocumentosEmitidos):
    def __init__(self) -> None:
        self.emitidos: set[tuple[int, str]] = set()

    def hay_documentos(self, id_empresa, estab, pto_emi=None, ambiente=None) -> bool:
        return (id_empresa, estab) in self.emitidos


class _Mundo:
    def __init__(self) -> None:
        self.estabs = InMemoryEstablecimientosRepository()
        self.puntos = InMemoryPuntosEmisionRepository()
        self.documentos = _Documentos()
        self.upsert = UpsertEstablecimientoUseCase(
            repository=self.estabs, puntos=self.puntos, documentos=self.documentos
        )
        self.delete = DeleteEstablecimientosUseCase(
            repository=self.estabs, puntos=self.puntos, documentos=self.documentos
        )

    def estab(self, codigo: str = "001", empresa: int = EMPRESA, activo: bool = True, id: int | None = None):
        result = self.upsert.execute(
            UpsertEstablecimientoInput(
                id=id, id_empresa=empresa, establecimiento=codigo, alias=f"Estab {codigo}",
                direccion="Centro", activo=activo,
            )
        )
        assert result.is_success, result.error
        return result.value

    def punto(self, estab_id: int, codigo: str = "001", ambiente: int = 1, activo: bool = True) -> None:
        result = UpsertPuntoEmisionUseCase(
            repository=self.puntos, establecimientos=self.estabs, documentos=self.documentos
        ).execute(
            UpsertPuntoEmisionInput(
                id=None, id_establecimiento=estab_id, punto_emision=codigo, factura=0, nota_deb=0,
                nota_cred=0, comp_ret=0, liq_com=0, guia_rem=0, activo=activo, ambiente=ambiente,
            )
        )
        assert result.is_success, result.error

    def eliminar(self, estab_id: int):
        return self.delete.execute(DeleteEstablecimientoInput(id=estab_id))


@pytest.fixture
def mundo() -> _Mundo:
    return _Mundo()


@pytest.mark.unit
def test_cambiar_el_codigo_sin_documentos_funciona(mundo: _Mundo) -> None:
    creado = mundo.estab("001")

    editado = mundo.upsert.execute(
        UpsertEstablecimientoInput(
            id=creado.id, id_empresa=EMPRESA, establecimiento="002", alias="A", direccion="D"
        )
    )

    assert editado.is_success is True
    assert editado.value.id == creado.id and editado.value.establecimiento == "002"
    assert mundo.estabs.obtener(id_empresa=EMPRESA, establecimiento="001") is None


@pytest.mark.unit
def test_cambiar_el_codigo_con_documentos_falla_y_no_guarda(mundo: _Mundo) -> None:
    creado = mundo.estab("001")
    mundo.documentos.emitidos.add((EMPRESA, "001"))

    editado = mundo.upsert.execute(
        UpsertEstablecimientoInput(
            id=creado.id, id_empresa=EMPRESA, establecimiento="002", alias="A", direccion="D"
        )
    )

    assert editado.is_success is False
    assert "documentos emitidos" in editado.error.message
    assert str(mundo.estabs.obtener(id=creado.id).establecimiento) == "001"


@pytest.mark.unit
def test_con_documentos_se_puede_cambiar_alias_y_direccion(mundo: _Mundo) -> None:
    creado = mundo.estab("001")
    mundo.documentos.emitidos.add((EMPRESA, "001"))

    editado = mundo.upsert.execute(
        UpsertEstablecimientoInput(
            id=creado.id, id_empresa=EMPRESA, establecimiento="001", alias="Nuevo", direccion="Otra"
        )
    )

    assert editado.is_success is True and editado.value.alias == "Nuevo"


@pytest.mark.unit
def test_cambiar_el_codigo_a_uno_que_ya_existe_falla_y_no_pisa_al_otro(mundo: _Mundo) -> None:
    primero = mundo.estab("001")
    mundo.estab("002")

    editado = mundo.upsert.execute(
        UpsertEstablecimientoInput(
            id=primero.id, id_empresa=EMPRESA, establecimiento="002", alias="A", direccion="D"
        )
    )

    assert editado.is_success is False
    assert str(mundo.estabs.obtener(id=primero.id).establecimiento) == "001"
    assert mundo.estabs.obtener(id_empresa=EMPRESA, establecimiento="002").alias.__str__() == "Estab 002"


@pytest.mark.unit
def test_un_establecimiento_no_cambia_de_empresa(mundo: _Mundo) -> None:
    creado = mundo.estab("001")

    editado = mundo.upsert.execute(
        UpsertEstablecimientoInput(
            id=creado.id, id_empresa=2, establecimiento="001", alias="A", direccion="D"
        )
    )

    assert editado.is_success is False
    assert mundo.estabs.obtener(id=creado.id).id_empresa == EMPRESA


@pytest.mark.unit
def test_eliminar_sin_documentos_borra_tambien_sus_puntos(mundo: _Mundo) -> None:
    sobrante = mundo.estab("002")
    mundo.punto(sobrante.id)  # otro punto activo para que no sea el ultimo
    quitar = mundo.estab("001")
    mundo.punto(quitar.id, "001", 1)
    mundo.punto(quitar.id, "001", 2)

    resultado = mundo.eliminar(quitar.id)

    assert resultado.is_success is True
    assert mundo.estabs.obtener(id=quitar.id) is None
    assert mundo.puntos.contar(id_establecimiento=quitar.id) == 0
    assert mundo.puntos.contar(id_establecimiento=sobrante.id) == 1


@pytest.mark.unit
def test_eliminar_con_documentos_falla_y_deja_todo_intacto(mundo: _Mundo) -> None:
    otro = mundo.estab("002")
    mundo.punto(otro.id)
    quitar = mundo.estab("001")
    mundo.punto(quitar.id)
    mundo.documentos.emitidos.add((EMPRESA, "001"))

    resultado = mundo.eliminar(quitar.id)

    assert resultado.is_success is False
    assert "desactívelo" in resultado.error.message
    assert mundo.estabs.obtener(id=quitar.id) is not None
    assert mundo.puntos.contar(id_establecimiento=quitar.id) == 1


@pytest.mark.unit
def test_eliminar_el_establecimiento_del_ultimo_punto_activo_falla(mundo: _Mundo) -> None:
    unico = mundo.estab("001")
    mundo.punto(unico.id)

    resultado = mundo.eliminar(unico.id)

    assert resultado.is_success is False
    assert "último punto de emisión activo" in resultado.error.message
    assert mundo.estabs.obtener(id=unico.id) is not None
    assert mundo.puntos.contar(id_establecimiento=unico.id) == 1


@pytest.mark.unit
def test_desactivar_el_establecimiento_del_ultimo_punto_activo_falla(mundo: _Mundo) -> None:
    unico = mundo.estab("001")
    mundo.punto(unico.id)

    editado = mundo.upsert.execute(
        UpsertEstablecimientoInput(
            id=unico.id, id_empresa=EMPRESA, establecimiento="001", alias="A", direccion="D", activo=False
        )
    )

    assert editado.is_success is False
    assert "último punto de emisión activo" in editado.error.message
    assert mundo.estabs.obtener(id=unico.id).activo is True


@pytest.mark.unit
def test_desactivar_funciona_si_hay_otro_punto_activo_en_otro_establecimiento(mundo: _Mundo) -> None:
    a, b = mundo.estab("001"), mundo.estab("002")
    mundo.punto(a.id)
    mundo.punto(b.id)

    editado = mundo.upsert.execute(
        UpsertEstablecimientoInput(
            id=a.id, id_empresa=EMPRESA, establecimiento="001", alias="A", direccion="D", activo=False
        )
    )

    assert editado.is_success is True and editado.value.activo is False


@pytest.mark.unit
def test_un_punto_activo_de_un_establecimiento_inactivo_no_cuenta_como_usable(mundo: _Mundo) -> None:
    inactivo = mundo.estab("002", activo=False)
    mundo.punto(inactivo.id)
    unico = mundo.estab("001")
    mundo.punto(unico.id)

    resultado = mundo.eliminar(unico.id)

    assert resultado.is_success is False


@pytest.mark.unit
def test_una_empresa_sin_puntos_puede_desactivar_y_eliminar_sus_establecimientos(mundo: _Mundo) -> None:
    a, b = mundo.estab("001"), mundo.estab("002")

    desactivado = mundo.upsert.execute(
        UpsertEstablecimientoInput(
            id=a.id, id_empresa=EMPRESA, establecimiento="001", alias="A", direccion="D", activo=False
        )
    )

    assert desactivado.is_success is True
    assert mundo.eliminar(b.id).is_success is True


@pytest.mark.unit
def test_otra_empresa_no_cuenta_para_el_ultimo_punto(mundo: _Mundo) -> None:
    ajeno = mundo.estab("001", empresa=2)
    mundo.punto(ajeno.id)
    propio = mundo.estab("001")
    mundo.punto(propio.id)

    assert mundo.eliminar(propio.id).is_success is False
    assert mundo.eliminar(ajeno.id).is_success is False


@pytest.mark.unit
def test_reactivar_es_libre(mundo: _Mundo) -> None:
    inactivo = mundo.estab("001", activo=False)

    editado = mundo.upsert.execute(
        UpsertEstablecimientoInput(
            id=inactivo.id, id_empresa=EMPRESA, establecimiento="001", alias="A", direccion="D", activo=True
        )
    )

    assert editado.is_success is True and editado.value.activo is True


@pytest.mark.unit
def test_un_id_inexistente_no_evita_las_reglas_del_establecimiento_existente(mundo: _Mundo) -> None:
    unico = mundo.estab("001")
    mundo.punto(unico.id)

    editado = mundo.upsert.execute(
        UpsertEstablecimientoInput(
            id=9999, id_empresa=EMPRESA, establecimiento="001", alias="A", direccion="D", activo=False
        )
    )

    assert editado.is_success is False
    assert "último punto de emisión activo" in editado.error.message
    assert mundo.estabs.obtener(id=unico.id).activo is True


@pytest.mark.unit
def test_eliminar_un_establecimiento_inexistente_sigue_siendo_no_encontrado(mundo: _Mundo) -> None:
    resultado = mundo.eliminar(999)

    assert resultado.is_success is False
    assert resultado.error.code == "ENTITY_NOT_FOUND"
