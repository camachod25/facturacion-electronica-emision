from __future__ import annotations

from dataclasses import dataclass

from src.application.emision.dtos.factura.batch_dto import BatchOutput, EmpresaScope
from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.ports.documento_repository import DocumentoEmitidoRepository
from src.application.emision.services.empresa_resolver import EmpresaResolver
from src.application.emision.specs import DocumentoSpec
from src.application.emision.use_cases.documento.authorize_documentos_sri import AuthorizeDocumentosSRIUseCase
from src.application.emision.use_cases.documento.create_xml_documentos import CreateXMLDocumentosUseCase
from src.application.emision.use_cases.documento.send_documentos_sri import SendDocumentosSRIUseCase
from src.application.emision.use_cases.documento.send_email_documentos import SendEmailDocumentosUseCase
from src.domain.errors.domain_errors import DomainValidationError, EntityNotFoundError
from src.shared.result import Result

# Estados desde los que se puede avanzar; DEVUELTA, NO AUTORIZADO y ANULADO se corrigen o se dejan como estan.
ESTADOS_AVANZABLES = ("PENDIENTE", "XML_GENERADO", "RECIBIDA", "AUTORIZADO")


@dataclass(frozen=True)
class EstadoDocumento:
    """Donde quedo un documento despues de avanzarlo.

    `aviso` explica por que no avanzo mas (por ejemplo, el SRI aun no responde); `aviso_correo`, por que no se envio
    el correo. Ninguno de los dos es un error: el documento queda guardado en el estado alcanzado.
    """

    clave_acceso: str
    numero: str
    estado: str
    mensaje_sri: str | None
    correo_enviado_a: str | None = None
    aviso: str | None = None
    aviso_correo: str | None = None


@dataclass
class AvanzarDocumentoUseCase:
    """Lleva UN documento (por su clave de acceso) por los pasos que le faltan: XML firmado -> SRI -> autorizacion ->
    correo. Nunca toca los demas documentos de la empresa, a diferencia de los pasos por lote de la API.

    Solo el paso de firmar necesita la contraseña (`PENDIENTE`): la enviada o, sin ella, la guardada de la empresa.
    Desde `XML_GENERADO` o `RECIBIDA` se reanuda sin ella.
    """

    spec: DocumentoSpec
    resolver: EmpresaResolver
    repository: DocumentoEmitidoRepository
    create_xml: CreateXMLDocumentosUseCase
    send_sri: SendDocumentosSRIUseCase
    authorize: AuthorizeDocumentosSRIUseCase
    send_email: SendEmailDocumentosUseCase

    def execute(
        self, scope: EmpresaScope, clave_acceso: str, clave_firma: str | None = None
    ) -> Result[EstadoDocumento]:
        try:
            empresa = self.resolver.resolver_empresa(scope.ruc)
            doc = self._leer(empresa.id, clave_acceso)
            estado = doc.estado_sri.valor
            if estado not in ESTADOS_AVANZABLES:
                raise DomainValidationError(f"El documento en estado {estado} no se puede avanzar.")

            aviso = None
            if estado == "PENDIENTE":
                if isinstance(clave_firma, str) and not clave_firma.strip():
                    clave_firma = None
                self._exigir(self.create_xml.execute(CreateXMLFacturasInput(scope, clave_firma, clave_acceso=clave_acceso)))
                estado = self._estado(empresa.id, clave_acceso)
            if estado == "XML_GENERADO":
                aviso = self._tolerar(self.send_sri.execute(scope, clave_acceso))
                estado = self._estado(empresa.id, clave_acceso)
            if estado == "RECIBIDA":
                aviso = self._tolerar(self.authorize.execute(scope, clave_acceso)) or aviso
                estado = self._estado(empresa.id, clave_acceso)

            correo = aviso_correo = None
            if estado == "AUTORIZADO":
                correo, aviso_correo = self._enviar_correo(scope, empresa.id, clave_acceso)
            doc = self._leer(empresa.id, clave_acceso)
            return Result.ok(
                EstadoDocumento(
                    clave_acceso=clave_acceso,
                    numero=f"{doc.estab.valor}-{doc.pto_emi.valor}-{doc.secuencial.valor}",
                    estado=doc.estado_sri.valor,
                    mensaje_sri=doc.mensaje_sri,
                    correo_enviado_a=correo,
                    aviso=aviso if doc.estado_sri.valor != "AUTORIZADO" else None,
                    aviso_correo=aviso_correo,
                )
            )
        except Exception as exc:
            return Result.from_exception(exc)

    def _leer(self, id_empresa: int, clave_acceso: str):
        doc = self.repository.obtener(clave_acceso=clave_acceso, empresas=(id_empresa,))
        if doc is None:
            raise EntityNotFoundError(self.spec.singular.capitalize(), clave_acceso)
        return doc

    def _estado(self, id_empresa: int, clave_acceso: str) -> str:
        return self._leer(id_empresa, clave_acceso).estado_sri.valor

    @staticmethod
    def _exigir(resultado: Result[BatchOutput]) -> None:
        """Un paso que cambia el documento (firmar) debe salir limpio; si no, el documento queda como estaba."""
        if resultado.is_failure:
            raise DomainValidationError(resultado.error.message)
        if resultado.value.errors:
            raise DomainValidationError(resultado.value.errors[0]["error"])

    @staticmethod
    def _tolerar(resultado: Result[BatchOutput]) -> str | None:
        """Un paso con el SRI que no avanza (caido, sin registrar la autorizacion) deja el documento donde esta."""
        if resultado.is_failure:
            return resultado.error.message
        if resultado.value.errors:
            return resultado.value.errors[0]["error"]
        return None

    def _enviar_correo(self, scope: EmpresaScope, id_empresa: int, clave_acceso: str) -> tuple[str | None, str | None]:
        """Envia el correo una sola vez. Devuelve (correo al que se envio, aviso de por que no se envio)."""
        pendientes = self.repository.listar_por_estado(
            id_empresa, estados=("AUTORIZADO",), clave_acceso=clave_acceso, correo_pendiente=True
        )
        if not pendientes:
            return None, None
        destino = self.spec.receptor_correo(pendientes[0])
        if not destino:
            return None, "El comprador no tiene correo: no se envió ningún correo."
        resultado = self.send_email.execute(scope, clave_acceso=clave_acceso, requerir_documentos=False)
        if resultado.is_failure:
            return None, resultado.error.message
        if resultado.value.errors:
            return None, resultado.value.errors[0]["error"]
        return (destino, None) if resultado.value.processed else (None, "No se envió el correo.")
