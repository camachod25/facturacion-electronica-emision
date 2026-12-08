from __future__ import annotations

import base64

import pytest

from src.application.emision.dtos.factura.batch_dto import EmpresaScope
from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveFacturasInput
from src.application.emision.ports.sri_comprobantes_gateway import AutorizacionResult, RecepcionResult
from src.application.emision.specs import FACTURA
from src.application.emision.use_cases.documento.manage_documentos import (
    AnularDocumentoUseCase,
    ConsolidarDocumentoUseCase,
    ConsultarEmitidasUseCase,
)
from tests.helpers.emision_fixtures import RUC_EMPRESA, Emision, factura_payload


@pytest.fixture
def em() -> Emision:
    return Emision()


def _scope(em: Emision, **kw) -> EmpresaScope:
    return EmpresaScope(ruc=kw.pop("ruc", RUC_EMPRESA), **kw)


def _recibir(em: Emision, *facturas: dict):
    return em.receive.execute(ReceiveFacturasInput(_scope(em), list(facturas or [factura_payload()])))


@pytest.mark.unit
def test_recibir_guarda_factura_pendiente_y_crea_estab_y_punto(em: Emision) -> None:
    result = _recibir(em)
    assert result.is_success is True
    assert result.value.processed == 1 and result.value.errors == []

    [factura] = em.facturas.listar_por_estado(em.id_empresa)
    assert factura.estado_sri.valor == "PENDIENTE"
    assert len(factura.clave_acceso.valor) == 49
    # acepta precio_total_sin_impuesto (singular) del API anterior y conserva impuestos / adicionales
    assert factura.detalles[0].precio_total_sin_impuestos.valor == 10
    assert factura.detalles[0].impuestos[0].codigo_porcentaje == 4
    assert factura.detalles[0].detalles_adicionales[0].nombre == "Color"

    estab = em.estabs.obtener(id_empresa=em.id_empresa, establecimiento="001")
    assert estab is not None and str(estab.direccion) == "SIN DIRECCION"
    [pto] = em.ptos.listar(id_establecimiento=estab.id, punto_emision="002")
    assert pto.factura.valor == 15


@pytest.mark.unit
def test_recibir_actualiza_el_secuencial_del_punto_solo_si_es_mayor(em: Emision) -> None:
    _recibir(em, factura_payload(secuencial="000000015"))
    _recibir(em, factura_payload(secuencial="000000020"))
    _recibir(em, factura_payload(secuencial="000000010"))
    estab = em.estabs.obtener(id_empresa=em.id_empresa, establecimiento="001")
    [pto] = em.ptos.listar(id_establecimiento=estab.id, punto_emision="002")
    assert pto.factura.valor == 20


@pytest.mark.unit
def test_recibir_misma_factura_reemplaza_el_detalle_sin_duplicar(em: Emision) -> None:
    _recibir(em)
    otro = factura_payload()
    otro["detalles"][0]["descripcion"] = "Otro nombre"
    _recibir(em, otro)
    facturas = em.facturas.listar_por_estado(em.id_empresa)
    assert len(facturas) == 1
    assert facturas[0].detalles[0].descripcion == "Otro nombre"


@pytest.mark.unit
def test_recibir_reporta_errores_por_documento_sin_frenar_el_lote(em: Emision) -> None:
    malo = factura_payload(secuencial="000000016", pk_cliente="PK-MALO", correo_comprador="no-es-correo")
    result = _recibir(em, malo, factura_payload())
    assert result.is_success is True
    assert result.value.processed == 1
    assert result.value.errors[0]["documento"] == "PK-MALO"
    assert "000000016" in result.value.errors[0]["error"]


@pytest.mark.unit
def test_recibir_exige_una_empresa_existente(em: Emision) -> None:
    sin_ruc = em.receive.execute(ReceiveFacturasInput(EmpresaScope(ruc=""), [factura_payload()]))
    assert sin_ruc.is_failure is True
    assert "ruc es obligatorio" in sin_ruc.error.message

    desconocido = em.receive.execute(
        ReceiveFacturasInput(EmpresaScope(ruc="0999999999001"), [factura_payload()])
    )
    assert desconocido.error.code == "ENTITY_NOT_FOUND"


@pytest.mark.unit
def test_crear_xml_firma_y_sube_el_xml_y_deja_xml_generado(em: Emision) -> None:
    _recibir(em)
    result = em.create_xml.execute(CreateXMLFacturasInput(_scope(em), clave_firma="secreto"))
    assert result.is_success is True and result.value.processed == 1

    [factura] = em.facturas.listar_por_estado(em.id_empresa)
    assert factura.estado_sri.valor == "XML_GENERADO"
    assert factura.xml_enviado == f"/emitidos/{RUC_EMPRESA}/facturas/enviadas/{factura.clave_acceso.valor}.xml"
    subido = base64.b64decode(em.storage.files[factura.xml_enviado][0]).decode()
    assert "<ds:Signature" in subido and factura.clave_acceso.valor in subido
    assert em.signer.calls[0][1:] == (b"p12-bytes", "secreto")


@pytest.mark.unit
def test_crear_xml_sin_pendientes_informa_y_no_firma(em: Emision) -> None:
    result = em.create_xml.execute(CreateXMLFacturasInput(_scope(em), clave_firma="x"))
    assert result.value.message == "no hay facturas pendientes de generar XML"
    assert em.signer.calls == []


@pytest.mark.unit
def test_crear_xml_requiere_clave_de_firma(em: Emision) -> None:
    with pytest.raises(Exception, match="clave_firma"):
        CreateXMLFacturasInput(_scope(em), clave_firma="  ")


def _hasta_xml(em: Emision) -> None:
    _recibir(em)
    em.create_xml.execute(CreateXMLFacturasInput(_scope(em), clave_firma="x"))


@pytest.mark.unit
def test_enviar_al_sri_guarda_estado_y_mensaje(em: Emision) -> None:
    _hasta_xml(em)
    result = em.send_sri.execute(_scope(em))
    assert result.value.processed == 1
    [factura] = em.facturas.listar_por_estado(em.id_empresa)
    assert (factura.estado_sri.valor, factura.mensaje_sri) == ("RECIBIDA", "OK")
    assert em.sri.enviados[0][1] == 1  # ambiente de pruebas


@pytest.mark.unit
def test_enviar_devuelta_deja_el_mensaje_del_sri(em: Emision) -> None:
    _hasta_xml(em)
    em.sri.recepcion = RecepcionResult("DEVUELTA", "ERROR SECUENCIAL REGISTRADO")
    em.send_sri.execute(_scope(em))
    [factura] = em.facturas.listar_por_estado(em.id_empresa)
    assert (factura.estado_sri.valor, factura.mensaje_sri) == ("DEVUELTA", "ERROR SECUENCIAL REGISTRADO")


@pytest.mark.unit
def test_un_error_del_sri_se_reporta_y_deja_la_factura_para_reintentar(em: Emision) -> None:
    _hasta_xml(em)

    def falla(*_a, **_k):
        raise RuntimeError("timeout")

    em.sri.enviar = falla
    result = em.send_sri.execute(_scope(em))
    assert result.is_success is True and result.value.processed == 0
    assert "timeout" in result.value.errors[0]["error"]
    [factura] = em.facturas.listar_por_estado(em.id_empresa)
    assert factura.estado_sri.valor == "XML_GENERADO"


@pytest.mark.unit
def test_autorizar_guarda_xml_autorizado_y_fecha(em: Emision) -> None:
    _hasta_xml(em)
    em.send_sri.execute(_scope(em))
    result = em.authorize.execute(_scope(em))
    assert result.value.processed == 1

    [factura] = em.facturas.listar_por_estado(em.id_empresa)
    assert factura.estado_sri.valor == "AUTORIZADO"
    assert factura.fecha_autorizacion.isoformat() == "2025-01-02T10:00:00"
    assert factura.xml_autorizado.endswith(f"{factura.clave_acceso.valor}_aut.xml")
    assert factura.xml_autorizado in em.storage.files


@pytest.mark.unit
def test_autorizar_no_autorizado_no_guarda_xml(em: Emision) -> None:
    _hasta_xml(em)
    em.send_sri.execute(_scope(em))
    em.sri.autorizacion = AutorizacionResult("NO AUTORIZADO", None, None, "CLAVE ACCESO REGISTRADA")
    em.authorize.execute(_scope(em))
    [factura] = em.facturas.listar_por_estado(em.id_empresa)
    assert factura.estado_sri.valor == "NO AUTORIZADO"
    assert factura.xml_autorizado is None and factura.mensaje_sri == "CLAVE ACCESO REGISTRADA"


@pytest.mark.unit
def test_autorizar_solo_toma_recibidas_y_devueltas(em: Emision) -> None:
    _hasta_xml(em)  # queda XML_GENERADO
    result = em.authorize.execute(_scope(em))
    assert result.value.message == "no hay facturas pendientes de validacion en el SRI"
    assert em.sri.consultados == []


@pytest.mark.unit
def test_consolidar_anular_y_consultar_emitidas(em: Emision) -> None:
    _recibir(em, factura_payload(estado_consolidacion="P"))
    [factura] = em.facturas.listar_por_estado(em.id_empresa)
    clave = factura.clave_acceso.valor

    consultar = ConsultarEmitidasUseCase(spec=FACTURA, resolver=em.resolver, repository=em.facturas)
    emitidas = consultar.execute(_scope(em)).value.facturas
    assert [(e.clave_acceso, e.pk_cliente, e.estado_sri) for e in emitidas] == [(clave, "PK-15", "PENDIENTE")]

    consolidar = ConsolidarDocumentoUseCase(spec=FACTURA, resolver=em.resolver, repository=em.facturas)
    assert consolidar.execute(_scope(em), clave).is_success is True
    assert consultar.execute(_scope(em)).value.facturas == []

    anular = AnularDocumentoUseCase(spec=FACTURA, resolver=em.resolver, repository=em.facturas)
    assert anular.execute(_scope(em), clave).is_success is True
    assert em.facturas.obtener(clave_acceso=clave).estado_sri.valor == "ANULADO"


@pytest.mark.unit
def test_consolidar_factura_inexistente_o_de_otra_empresa_es_404(em: Emision) -> None:
    consolidar = ConsolidarDocumentoUseCase(spec=FACTURA, resolver=em.resolver, repository=em.facturas)
    assert consolidar.execute(_scope(em), "1" * 49).error.code == "ENTITY_NOT_FOUND"
    assert consolidar.execute(_scope(em), None).error.code == "DOMAIN_VALIDATION_ERROR"
