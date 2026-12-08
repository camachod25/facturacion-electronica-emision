from __future__ import annotations

import pytest

from src.application.emision.ports.consulta_documentos_emitidos import ConsultaDocumentosEmitidos
from src.application.establecimientos.dtos.upsert_establecimientos_dto import UpsertEstablecimientoInput
from src.application.establecimientos.use_cases.upsert_establecimiento import UpsertEstablecimientoUseCase
from src.application.puntos_emision.dtos.delete_puntos_emision_dto import DeletePuntoEmisionInput
from src.application.puntos_emision.dtos.upsert_puntos_emision_dto import UpsertPuntoEmisionInput
from src.application.puntos_emision.use_cases.delete_puntos_emision import DeletePuntosEmisionUseCase
from src.application.puntos_emision.use_cases.upsert_punto_emision import UpsertPuntoEmisionUseCase
from src.infrastructure.persistence.in_memory.in_memory_repository import (
    InMemoryEstablecimientosRepository,
    InMemoryPuntosEmisionRepository,
)

EMPRESA = 1
TIPOS = ("factura", "nota_deb", "nota_cred", "comp_ret", "liq_com", "guia_rem")


class _Documentos(ConsultaDocumentosEmitidos):
    def __init__(self) -> None:
        self.emitidos: set[tuple[int, str, str, int]] = set()

    def hay_documentos(self, id_empresa, estab, pto_emi=None, ambiente=None) -> bool:
        return any(
            (empresa, estab_emitido) == (id_empresa, estab)
            and (pto_emi is None or pto == pto_emi)
            and (ambiente is None or amb == ambiente)
            for empresa, estab_emitido, pto, amb in self.emitidos
        )


class _Mundo:
    def __init__(self) -> None:
        self.estabs = InMemoryEstablecimientosRepository()
        self.puntos = InMemoryPuntosEmisionRepository()
        self.documentos = _Documentos()
        self.upsert = UpsertPuntoEmisionUseCase(
            repository=self.puntos, establecimientos=self.estabs, documentos=self.documentos
        )
        self.delete = DeletePuntosEmisionUseCase(
            repository=self.puntos, establecimientos=self.estabs, documentos=self.documentos
        )

    def estab(self, codigo: str = "001", activo: bool = True):
        result = UpsertEstablecimientoUseCase(
            repository=self.estabs, puntos=self.puntos, documentos=self.documentos
        ).execute(
            UpsertEstablecimientoInput(
                id=None, id_empresa=EMPRESA, establecimiento=codigo, alias="A", direccion="D", activo=activo
            )
        )
        assert result.is_success, result.error
        return result.value

    def dto(self, estab_id: int, codigo: str = "001", ambiente: int = 1, id: int | None = None, **cambios):
        datos = dict(
            id=id, id_establecimiento=estab_id, punto_emision=codigo, factura=0, nota_deb=0, nota_cred=0,
            comp_ret=0, liq_com=0, guia_rem=0, activo=True, ambiente=ambiente,
        )
        datos.update(cambios)
        return UpsertPuntoEmisionInput(**datos)

    def punto(self, estab_id: int, codigo: str = "001", ambiente: int = 1, **cambios):
        result = self.upsert.execute(self.dto(estab_id, codigo, ambiente, **cambios))
        assert result.is_success, result.error
        return result.value

    def guardado(self, id: int):
        return self.puntos.obtener(id=id)


@pytest.fixture
def mundo() -> _Mundo:
    return _Mundo()


@pytest.mark.unit
def test_crear_con_contadores_iniciales_los_acepta_tal_cual(mundo: _Mundo) -> None:
    estab = mundo.estab()

    creado = mundo.punto(estab.id, factura=15, nota_deb=1, nota_cred=2, comp_ret=3, liq_com=4, guia_rem=999999999)

    assert (creado.factura, creado.nota_deb, creado.nota_cred, creado.comp_ret, creado.liq_com, creado.guia_rem) == (
        15, 1, 2, 3, 4, 999999999,
    )


@pytest.mark.unit
def test_crear_sin_contadores_los_deja_en_cero(mundo: _Mundo) -> None:
    creado = mundo.punto(mundo.estab().id)

    assert [getattr(creado, t) for t in TIPOS] == [0] * 6


@pytest.mark.unit
def test_subir_un_contador_funciona_y_dejar_el_mismo_valor_tambien(mundo: _Mundo) -> None:
    punto = mundo.punto(mundo.estab().id, factura=10)

    subido = mundo.upsert.execute(mundo.dto(punto.id_establecimiento, id=punto.id, factura=11, nota_cred=5))
    igual = mundo.upsert.execute(mundo.dto(punto.id_establecimiento, id=punto.id, factura=11, nota_cred=5))

    assert subido.is_success is True and igual.is_success is True
    assert mundo.guardado(punto.id).factura.valor == 11 and mundo.guardado(punto.id).nota_cred.valor == 5


@pytest.mark.unit
def test_bajar_un_contador_falla_nombra_tipo_y_valor_actual_y_no_guarda_nada(mundo: _Mundo) -> None:
    punto = mundo.punto(mundo.estab().id, factura=10, nota_cred=7)

    bajado = mundo.upsert.execute(mundo.dto(punto.id_establecimiento, id=punto.id, factura=20, nota_cred=3))

    assert bajado.is_success is False
    assert "nota_cred" in bajado.error.message and "7" in bajado.error.message
    guardado = mundo.guardado(punto.id)
    assert guardado.factura.valor == 10 and guardado.nota_cred.valor == 7


@pytest.mark.unit
def test_bajar_por_clave_natural_tambien_falla(mundo: _Mundo) -> None:
    estab = mundo.estab()
    punto = mundo.punto(estab.id, factura=10)

    bajado = mundo.upsert.execute(mundo.dto(estab.id, factura=2))

    assert bajado.is_success is False and "factura" in bajado.error.message
    assert mundo.guardado(punto.id).factura.valor == 10


@pytest.mark.unit
@pytest.mark.parametrize("valor", [-1, 1_000_000_000])
def test_secuenciales_fuera_de_rango_fallan(mundo: _Mundo, valor: int) -> None:
    estab = mundo.estab()

    resultado = mundo.upsert.execute(mundo.dto(estab.id, factura=valor))

    assert resultado.is_success is False
    assert "999999999" in resultado.error.message
    assert mundo.puntos.contar(id_establecimiento=estab.id) == 0


@pytest.mark.unit
def test_el_ambiente_de_un_punto_no_se_cambia(mundo: _Mundo) -> None:
    punto = mundo.punto(mundo.estab().id, ambiente=1)

    cambiado = mundo.upsert.execute(mundo.dto(punto.id_establecimiento, id=punto.id, ambiente=2))

    assert cambiado.is_success is False and "ambiente" in cambiado.error.message
    assert mundo.guardado(punto.id).ambiente.valor == 1


@pytest.mark.unit
def test_un_punto_no_cambia_de_establecimiento(mundo: _Mundo) -> None:
    a, b = mundo.estab("001"), mundo.estab("002")
    punto = mundo.punto(a.id)

    cambiado = mundo.upsert.execute(mundo.dto(b.id, id=punto.id))

    assert cambiado.is_success is False and "establecimiento" in cambiado.error.message
    assert mundo.guardado(punto.id).id_establecimiento == a.id


@pytest.mark.unit
def test_cambiar_el_codigo_sin_documentos_funciona(mundo: _Mundo) -> None:
    punto = mundo.punto(mundo.estab().id, "001")

    cambiado = mundo.upsert.execute(mundo.dto(punto.id_establecimiento, "002", id=punto.id))

    assert cambiado.is_success is True and cambiado.value.id == punto.id
    assert str(mundo.guardado(punto.id).punto_emision) == "002"


@pytest.mark.unit
def test_cambiar_el_codigo_con_documentos_falla(mundo: _Mundo) -> None:
    estab = mundo.estab("001")
    punto = mundo.punto(estab.id, "001", ambiente=1)
    mundo.documentos.emitidos.add((EMPRESA, "001", "001", 1))

    cambiado = mundo.upsert.execute(mundo.dto(estab.id, "002", id=punto.id))

    assert cambiado.is_success is False and "documentos emitidos" in cambiado.error.message
    assert str(mundo.guardado(punto.id).punto_emision) == "001"


@pytest.mark.unit
def test_documentos_de_otro_ambiente_no_impiden_cambiar_el_codigo(mundo: _Mundo) -> None:
    estab = mundo.estab("001")
    pruebas = mundo.punto(estab.id, "001", ambiente=1)
    mundo.punto(estab.id, "001", ambiente=2)
    mundo.documentos.emitidos.add((EMPRESA, "001", "001", 2))

    cambiado = mundo.upsert.execute(mundo.dto(estab.id, "002", ambiente=1, id=pruebas.id))

    assert cambiado.is_success is True


@pytest.mark.unit
def test_cambiar_el_codigo_a_uno_que_ya_existe_en_ese_ambiente_falla(mundo: _Mundo) -> None:
    estab = mundo.estab()
    primero = mundo.punto(estab.id, "001")
    mundo.punto(estab.id, "002")

    cambiado = mundo.upsert.execute(mundo.dto(estab.id, "002", id=primero.id))

    assert cambiado.is_success is False and "Ya existe" in cambiado.error.message
    assert str(mundo.guardado(primero.id).punto_emision) == "001"


@pytest.mark.unit
def test_mismo_codigo_en_pruebas_y_produccion_coexiste_con_contadores_propios(mundo: _Mundo) -> None:
    estab = mundo.estab()

    pruebas = mundo.punto(estab.id, ambiente=1, factura=5)
    produccion = mundo.punto(estab.id, ambiente=2, factura=9)

    assert pruebas.id != produccion.id
    assert mundo.guardado(pruebas.id).factura.valor == 5 and mundo.guardado(produccion.id).factura.valor == 9


@pytest.mark.unit
def test_crear_dos_veces_el_mismo_estab_codigo_ambiente_es_error_de_validacion(mundo: _Mundo) -> None:
    estab = mundo.estab()
    mundo.punto(estab.id)

    repetido = mundo.upsert.execute(mundo.dto(estab.id, id=77))

    assert repetido.is_success is False and "Ya existe" in repetido.error.message


@pytest.mark.unit
def test_eliminar_sin_documentos_funciona_y_con_documentos_falla(mundo: _Mundo) -> None:
    estab = mundo.estab("001")
    otro = mundo.punto(estab.id, "002")  # asi ninguno es el ultimo activo
    vacio = mundo.punto(estab.id, "001")
    emitido = mundo.punto(estab.id, "003")
    mundo.documentos.emitidos.add((EMPRESA, "001", "003", 1))

    assert mundo.delete.execute(DeletePuntoEmisionInput(id=vacio.id)).is_success is True
    rechazado = mundo.delete.execute(DeletePuntoEmisionInput(id=emitido.id))

    assert rechazado.is_success is False and "desactívelo" in rechazado.error.message
    assert mundo.guardado(emitido.id) is not None and mundo.guardado(otro.id) is not None


@pytest.mark.unit
def test_eliminar_por_clave_natural_con_ambiente_borra_solo_ese_punto(mundo: _Mundo) -> None:
    estab = mundo.estab()
    mundo.punto(estab.id, ambiente=1)
    produccion = mundo.punto(estab.id, ambiente=2)

    resultado = mundo.delete.execute(
        DeletePuntoEmisionInput(id_establecimiento=estab.id, punto_emision="001", ambiente=1)
    )

    assert resultado.is_success is True
    assert mundo.puntos.contar(id_establecimiento=estab.id) == 1
    assert mundo.guardado(produccion.id) is not None


@pytest.mark.unit
def test_eliminar_el_ultimo_punto_activo_falla_y_con_otro_activo_funciona(mundo: _Mundo) -> None:
    estab = mundo.estab()
    unico = mundo.punto(estab.id, "001")

    rechazado = mundo.delete.execute(DeletePuntoEmisionInput(id=unico.id))
    assert rechazado.is_success is False and "último punto de emisión activo" in rechazado.error.message
    assert mundo.guardado(unico.id) is not None

    mundo.punto(estab.id, "002")
    assert mundo.delete.execute(DeletePuntoEmisionInput(id=unico.id)).is_success is True


@pytest.mark.unit
def test_desactivar_el_ultimo_punto_activo_falla_y_con_otro_activo_funciona(mundo: _Mundo) -> None:
    estab = mundo.estab()
    unico = mundo.punto(estab.id, "001")

    rechazado = mundo.upsert.execute(mundo.dto(estab.id, id=unico.id, activo=False))
    assert rechazado.is_success is False and "último punto de emisión activo" in rechazado.error.message
    assert mundo.guardado(unico.id).activo is True

    mundo.punto(estab.id, "002")
    assert mundo.upsert.execute(mundo.dto(estab.id, id=unico.id, activo=False)).is_success is True


@pytest.mark.unit
def test_una_empresa_sin_puntos_activos_usables_puede_crear_el_primero_inactivo_y_activarlo(mundo: _Mundo) -> None:
    estab = mundo.estab()
    inactivo = mundo.punto(estab.id, activo=False)

    activado = mundo.upsert.execute(mundo.dto(estab.id, id=inactivo.id, activo=True))

    assert activado.is_success is True and mundo.guardado(inactivo.id).activo is True


@pytest.mark.unit
def test_un_punto_de_un_establecimiento_inactivo_no_cuenta_como_usable(mundo: _Mundo) -> None:
    inactivo = mundo.estab("002", activo=False)
    mundo.punto(inactivo.id)
    activo = mundo.estab("001")
    unico = mundo.punto(activo.id)

    assert mundo.delete.execute(DeletePuntoEmisionInput(id=unico.id)).is_success is False


@pytest.mark.unit
def test_desactivar_un_punto_de_un_establecimiento_inactivo_no_esta_restringido(mundo: _Mundo) -> None:
    activo = mundo.estab("001")
    mundo.punto(activo.id)
    inactivo = mundo.estab("002", activo=False)
    punto = mundo.punto(inactivo.id)

    assert mundo.upsert.execute(mundo.dto(inactivo.id, id=punto.id, activo=False)).is_success is True
    assert mundo.delete.execute(DeletePuntoEmisionInput(id=punto.id)).is_success is True


@pytest.mark.unit
def test_un_id_inexistente_no_evita_las_reglas_del_punto_existente(mundo: _Mundo) -> None:
    estab = mundo.estab()
    punto = mundo.punto(estab.id, factura=10)

    bajado = mundo.upsert.execute(mundo.dto(estab.id, id=9999, factura=2))
    desactivado = mundo.upsert.execute(mundo.dto(estab.id, id=9999, factura=10, activo=False))

    assert bajado.is_success is False and "no puede bajar" in bajado.error.message
    assert desactivado.is_success is False and "último punto de emisión activo" in desactivado.error.message
    assert mundo.guardado(punto.id).factura.valor == 10 and mundo.guardado(punto.id).activo is True


@pytest.mark.unit
def test_eliminar_un_punto_inexistente_sigue_siendo_no_encontrado(mundo: _Mundo) -> None:
    resultado = mundo.delete.execute(DeletePuntoEmisionInput(id=999))

    assert resultado.is_success is False and resultado.error.code == "ENTITY_NOT_FOUND"
