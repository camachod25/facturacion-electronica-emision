from __future__ import annotations

import time
import xml.etree.ElementTree as ET

import requests

from src.application.emision.ports.sri_comprobantes_gateway import (
    AutorizacionResult,
    RecepcionResult,
    SRIComprobantesGateway,
)
from src.infrastructure.errors.infrastructure_errors import ExternalServiceError, InfrastructureTimeoutError

_AMBIENTE_PRUEBAS = 1
_NS_RECEPCION = {"soap": "http://schemas.xmlsoap.org/soap/envelope/", "ns2": "http://ec.gob.sri.ws.recepcion"}
_NS_AUTORIZACION = {"soap": "http://schemas.xmlsoap.org/soap/envelope/", "ns2": "http://ec.gob.sri.ws.autorizacion"}


class RequestsSRIComprobantesGateway(SRIComprobantesGateway):
    """Cliente SOAP de los web services de recepcion y autorizacion offline del SRI."""

    def __init__(
        self,
        url_pruebas: str | None,
        url_produccion: str | None,
        timeout: tuple[int, int] = (10, 60),
        intentos: int = 3,
        espera: float = 2.0,
    ) -> None:
        self._url_pruebas = url_pruebas
        self._url_produccion = url_produccion
        self._timeout = timeout
        self._intentos = max(1, intentos)
        self._espera = espera

    def _base_url(self, ambiente: int) -> str:
        url = self._url_pruebas if ambiente == _AMBIENTE_PRUEBAS else self._url_produccion
        if not url:
            nombre = "SRI_TEST" if ambiente == _AMBIENTE_PRUEBAS else "SRI_PROD"
            raise ExternalServiceError(f"La variable {nombre} no está configurada.")
        return url.rstrip("/")

    def _post(self, url: str, soap_body: str) -> str:
        # Solo se reintenta cuando no se pudo establecer la conexion (el SRI a veces la corta en el handshake):
        # la peticion no llego, asi que repetirla es seguro. Un timeout de lectura no se reintenta.
        for intento in range(1, self._intentos + 1):
            try:
                response = requests.post(url, data=soap_body.encode("utf-8"), headers={"Content-Type": "text/xml; charset=utf-8"}, timeout=self._timeout)
                break
            except requests.exceptions.ConnectTimeout as exc:
                error: Exception = exc
            except requests.exceptions.Timeout as exc:
                raise InfrastructureTimeoutError("Timeout: SRI no respondió a tiempo") from exc
            except requests.exceptions.ConnectionError as exc:
                error = exc
            except requests.exceptions.RequestException as exc:
                raise ExternalServiceError(f"Error de conexión con el SRI: {exc}") from exc
            if intento == self._intentos:
                raise ExternalServiceError(f"Error de conexión con el SRI: {error}") from error
            time.sleep(self._espera * 2 ** (intento - 1))
        if response.status_code != 200:
            raise ExternalServiceError(f"Error del SRI: {response.status_code} - {response.text[:500]}")
        return response.text

    def enviar(self, xml_b64: str, ambiente: int) -> RecepcionResult:
        url = f"{self._base_url(ambiente)}/RecepcionComprobantesOffline"
        soap = f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:ec="http://ec.gob.sri.ws.recepcion">
    <soapenv:Header/>
    <soapenv:Body>
        <ec:validarComprobante>
            <xml>{xml_b64}</xml>
        </ec:validarComprobante>
    </soapenv:Body>
</soapenv:Envelope>"""
        root = ET.fromstring(self._post(url, soap))
        respuesta = root.find(".//ns2:validarComprobanteResponse/RespuestaRecepcionComprobante", _NS_RECEPCION)
        estado = respuesta.find(".//estado") if respuesta is not None else None
        if estado is None or not estado.text:
            raise ExternalServiceError("Respuesta de recepción del SRI inválida.")

        mensaje = "OK"
        if estado.text == "DEVUELTA":
            mensaje = None
            for nodo in respuesta.findall(".//comprobantes/comprobante/mensajes/mensaje"):
                adicional = nodo.find("informacionAdicional")
                if adicional is not None and adicional.text:
                    mensaje = adicional.text
                    break
                mensaje = "".join(nodo.itertext()).strip() or mensaje
        return RecepcionResult(estado=estado.text, mensaje=mensaje)

    def autorizar(self, clave_acceso: str, ambiente: int) -> AutorizacionResult:
        url = f"{self._base_url(ambiente)}/AutorizacionComprobantesOffline"
        soap = f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:ec="http://ec.gob.sri.ws.autorizacion">
    <soapenv:Header/>
    <soapenv:Body>
        <ec:autorizacionComprobante>
            <claveAccesoComprobante>{clave_acceso}</claveAccesoComprobante>
        </ec:autorizacionComprobante>
    </soapenv:Body>
</soapenv:Envelope>"""
        root = ET.fromstring(self._post(url, soap))
        base = ".//ns2:autorizacionComprobanteResponse/RespuestaAutorizacionComprobante/autorizaciones"
        autorizacion = root.find(f"{base}/autorizacion", _NS_AUTORIZACION)
        estado = autorizacion.find("estado") if autorizacion is not None else None
        if estado is None or not estado.text:
            raise ExternalServiceError("El SRI aún no registra la autorización del comprobante.")

        if estado.text == "AUTORIZADO":
            fecha = autorizacion.find("fechaAutorizacion")
            autorizaciones = root.find(base, _NS_AUTORIZACION)
            return AutorizacionResult(
                estado=estado.text,
                fecha_autorizacion=fecha.text if fecha is not None else None,
                xml_autorizado=ET.tostring(autorizaciones, encoding="utf-8").decode("utf-8"),
                mensaje="OK",
            )
        if estado.text == "ERROR":
            mensajes = autorizacion.find("mensajes")
            return AutorizacionResult(estado.text, None, None, "".join(mensajes.itertext()).strip() if mensajes is not None else None)
        if estado.text == "NO AUTORIZADO":
            adicional = autorizacion.find("mensajes/mensaje/informacionAdicional")
            return AutorizacionResult(estado.text, None, None, adicional.text if adicional is not None else None)
        return AutorizacionResult(estado.text, None, None, "Estado desconocido")
