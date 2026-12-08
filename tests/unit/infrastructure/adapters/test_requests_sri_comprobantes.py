from __future__ import annotations

from types import SimpleNamespace

import pytest
import requests

from src.infrastructure.adapters.sri.requests_sri_comprobantes import RequestsSRIComprobantesGateway
from src.infrastructure.errors.infrastructure_errors import ExternalServiceError, InfrastructureTimeoutError

RECEPCION_OK = """<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body>
<ns2:validarComprobanteResponse xmlns:ns2="http://ec.gob.sri.ws.recepcion">
<RespuestaRecepcionComprobante><estado>RECIBIDA</estado><comprobantes/></RespuestaRecepcionComprobante>
</ns2:validarComprobanteResponse></soap:Body></soap:Envelope>"""

RECEPCION_DEVUELTA = """<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body>
<ns2:validarComprobanteResponse xmlns:ns2="http://ec.gob.sri.ws.recepcion">
<RespuestaRecepcionComprobante><estado>DEVUELTA</estado><comprobantes><comprobante>
<claveAcceso>1</claveAcceso><mensajes><mensaje><identificador>45</identificador>
<mensaje>ERROR SECUENCIAL REGISTRADO</mensaje><informacionAdicional>El secuencial 15 ya existe</informacionAdicional>
<tipo>ERROR</tipo></mensaje></mensajes></comprobante></comprobantes></RespuestaRecepcionComprobante>
</ns2:validarComprobanteResponse></soap:Body></soap:Envelope>"""

RECEPCION_DEVUELTA_SIN_ADICIONAL = RECEPCION_DEVUELTA.replace(
    "<informacionAdicional>El secuencial 15 ya existe</informacionAdicional>", ""
)


def _autorizacion(estado: str, extra: str = "", mensajes: str = "<mensajes/>") -> str:
    return f"""<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body>
<ns2:autorizacionComprobanteResponse xmlns:ns2="http://ec.gob.sri.ws.autorizacion">
<RespuestaAutorizacionComprobante><claveAccesoConsultada>1</claveAccesoConsultada><numeroComprobantes>1</numeroComprobantes>
<autorizaciones><autorizacion><estado>{estado}</estado>{extra}{mensajes}</autorizacion></autorizaciones>
</RespuestaAutorizacionComprobante></ns2:autorizacionComprobanteResponse></soap:Body></soap:Envelope>"""


AUTORIZADO = _autorizacion(
    "AUTORIZADO",
    "<numeroAutorizacion>123</numeroAutorizacion><fechaAutorizacion>2025-01-02T10:00:00-05:00</fechaAutorizacion>"
    "<ambiente>PRUEBAS</ambiente><comprobante>&lt;factura/&gt;</comprobante>",
)
NO_AUTORIZADO = _autorizacion(
    "NO AUTORIZADO",
    mensajes="<mensajes><mensaje><identificador>43</identificador><mensaje>CLAVE ACCESO REGISTRADA</mensaje>"
    "<informacionAdicional>Ya fue autorizada</informacionAdicional><tipo>ERROR</tipo></mensaje></mensajes>",
)
SIN_AUTORIZACIONES = """<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body>
<ns2:autorizacionComprobanteResponse xmlns:ns2="http://ec.gob.sri.ws.autorizacion">
<RespuestaAutorizacionComprobante><numeroComprobantes>0</numeroComprobantes><autorizaciones/>
</RespuestaAutorizacionComprobante></ns2:autorizacionComprobanteResponse></soap:Body></soap:Envelope>"""


@pytest.fixture
def gateway():
    return RequestsSRIComprobantesGateway("https://pruebas.sri/ws/", "https://prod.sri/ws")


@pytest.fixture
def respuesta(monkeypatch):
    llamadas = []

    def instalar(texto: str, status: int = 200):
        def fake_post(url, data=None, headers=None, timeout=None):
            llamadas.append({"url": url, "body": data.decode() if isinstance(data, bytes) else data})
            return SimpleNamespace(status_code=status, text=texto)

        monkeypatch.setattr(requests, "post", fake_post)
        return llamadas

    return instalar


@pytest.mark.unit
def test_enviar_recibida_usa_la_url_de_pruebas_y_envia_el_xml(gateway, respuesta) -> None:
    llamadas = respuesta(RECEPCION_OK)
    resultado = gateway.enviar("QUJD", ambiente=1)
    assert (resultado.estado, resultado.mensaje) == ("RECIBIDA", "OK")
    assert llamadas[0]["url"] == "https://pruebas.sri/ws/RecepcionComprobantesOffline"
    assert "<xml>QUJD</xml>" in llamadas[0]["body"]


@pytest.mark.unit
def test_enviar_en_produccion_usa_la_url_de_produccion(gateway, respuesta) -> None:
    llamadas = respuesta(RECEPCION_OK)
    gateway.enviar("QUJD", ambiente=2)
    assert llamadas[0]["url"] == "https://prod.sri/ws/RecepcionComprobantesOffline"


@pytest.mark.unit
def test_enviar_devuelta_extrae_la_informacion_adicional(gateway, respuesta) -> None:
    respuesta(RECEPCION_DEVUELTA)
    resultado = gateway.enviar("QUJD", ambiente=1)
    assert (resultado.estado, resultado.mensaje) == ("DEVUELTA", "El secuencial 15 ya existe")


@pytest.mark.unit
def test_enviar_devuelta_sin_adicional_usa_el_texto_del_mensaje(gateway, respuesta) -> None:
    respuesta(RECEPCION_DEVUELTA_SIN_ADICIONAL)
    assert "ERROR SECUENCIAL REGISTRADO" in gateway.enviar("QUJD", ambiente=1).mensaje


@pytest.mark.unit
def test_autorizar_autorizado_devuelve_fecha_y_xml_de_autorizaciones(gateway, respuesta) -> None:
    llamadas = respuesta(AUTORIZADO)
    resultado = gateway.autorizar("1" * 49, ambiente=1)
    assert resultado.estado == "AUTORIZADO"
    assert resultado.fecha_autorizacion == "2025-01-02T10:00:00-05:00"
    assert resultado.xml_autorizado.startswith("<autorizaciones>") or "<autorizaciones" in resultado.xml_autorizado
    assert "<numeroAutorizacion>123</numeroAutorizacion>" in resultado.xml_autorizado
    assert llamadas[0]["url"].endswith("/AutorizacionComprobantesOffline")
    assert "<claveAccesoComprobante>" + "1" * 49 in llamadas[0]["body"]


@pytest.mark.unit
def test_autorizar_no_autorizado_devuelve_el_mensaje(gateway, respuesta) -> None:
    respuesta(NO_AUTORIZADO)
    resultado = gateway.autorizar("1" * 49, ambiente=1)
    assert (resultado.estado, resultado.mensaje, resultado.xml_autorizado) == ("NO AUTORIZADO", "Ya fue autorizada", None)


@pytest.mark.unit
def test_autorizar_sin_registros_del_sri_falla_para_reintentar(gateway, respuesta) -> None:
    respuesta(SIN_AUTORIZACIONES)
    with pytest.raises(ExternalServiceError, match="aún no registra"):
        gateway.autorizar("1" * 49, ambiente=1)


@pytest.mark.unit
def test_errores_http_y_de_red(gateway, respuesta, monkeypatch) -> None:
    respuesta("boom", status=500)
    with pytest.raises(ExternalServiceError, match="500"):
        gateway.enviar("QUJD", ambiente=1)

    def timeout(*_a, **_k):
        raise requests.exceptions.Timeout()

    monkeypatch.setattr(requests, "post", timeout)
    with pytest.raises(InfrastructureTimeoutError):
        gateway.enviar("QUJD", ambiente=1)


@pytest.mark.unit
def test_reintenta_si_el_sri_corta_la_conexion_y_luego_responde(monkeypatch) -> None:
    gateway = RequestsSRIComprobantesGateway("https://pruebas.sri/ws/", None, espera=0)
    intentos = []

    def post(url, data=None, headers=None, timeout=None):
        intentos.append(url)
        if len(intentos) < 3:
            raise requests.exceptions.ConnectionError("Connection reset by peer")
        return SimpleNamespace(status_code=200, text=RECEPCION_OK)

    monkeypatch.setattr(requests, "post", post)
    assert gateway.enviar("QUJD", ambiente=1).estado == "RECIBIDA"
    assert len(intentos) == 3


@pytest.mark.unit
def test_falla_tras_agotar_los_reintentos_de_conexion(monkeypatch) -> None:
    gateway = RequestsSRIComprobantesGateway("https://pruebas.sri/ws/", None, intentos=2, espera=0)
    intentos = []

    def post(*_a, **_k):
        intentos.append(1)
        raise requests.exceptions.ConnectionError("Connection reset by peer")

    monkeypatch.setattr(requests, "post", post)
    with pytest.raises(ExternalServiceError, match="Connection reset"):
        gateway.enviar("QUJD", ambiente=1)
    assert len(intentos) == 2


@pytest.mark.unit
def test_no_reintenta_timeouts_de_lectura_ni_errores_http(monkeypatch, respuesta) -> None:
    gateway = RequestsSRIComprobantesGateway("https://pruebas.sri/ws/", None, espera=0)
    intentos = []

    def post(*_a, **_k):
        intentos.append(1)
        raise requests.exceptions.ReadTimeout()

    monkeypatch.setattr(requests, "post", post)
    with pytest.raises(InfrastructureTimeoutError):
        gateway.enviar("QUJD", ambiente=1)
    assert len(intentos) == 1

    llamadas = respuesta("boom", status=500)
    with pytest.raises(ExternalServiceError, match="500"):
        gateway.enviar("QUJD", ambiente=1)
    assert len(llamadas) == 1


@pytest.mark.unit
def test_url_no_configurada_falla_con_el_nombre_de_la_variable() -> None:
    with pytest.raises(ExternalServiceError, match="SRI_TEST"):
        RequestsSRIComprobantesGateway(None, "https://prod").enviar("QUJD", ambiente=1)
