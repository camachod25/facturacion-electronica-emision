from __future__ import annotations

import base64
from dataclasses import dataclass, field

from src.application.emision.dtos.factura.batch_dto import BatchOutput
from src.application.emision.dtos.factura.create_xml_factura_dto import CreateXMLFacturasInput
from src.application.emision.ports.documento_repository import DocumentoEmitidoRepository
from src.application.emision.ports.xml_generator import XMLGenerator
from src.application.emision.ports.xml_signer import XMLSigner
from src.application.emision.services.empresa_resolver import EmpresaResolver
from src.application.emision.specs import DocumentoSpec
from src.application.empresas.ports.cifrador_claves import (
    MENSAJE_SIN_LLAVE_PARA_USAR,
    CifradorClaves,
    CifradorDeshabilitado,
)
from src.application.establecimientos.ports.establecimientos_repository import EstablecimientosRepository
from src.application.files.ports.file_storage import FileStorage
from src.application.logs.ports.activity_logger import ActivityLogger, NullActivityLogger
from src.domain.emision.value_objects.contacto import EstadoSri
from src.domain.empresas.entities.empresa import Empresa
from src.domain.errors.domain_errors import DomainValidationError
from src.shared.result import Result


@dataclass
class CreateXMLDocumentosUseCase:
    """Genera y firma el XML de los documentos PENDIENTE de una empresa y los deja en XML_GENERADO.

    Firma con `clave_firma` si viene; si no, con la clave guardada (cifrada) de la empresa.
    """

    spec: DocumentoSpec
    resolver: EmpresaResolver
    repository: DocumentoEmitidoRepository
    establecimientos_repository: EstablecimientosRepository
    xml_generator: XMLGenerator
    xml_signer: XMLSigner
    file_storage: FileStorage
    logger: ActivityLogger = field(default_factory=NullActivityLogger)
    cifrador: CifradorClaves = field(default_factory=CifradorDeshabilitado)

    def exigir_clave_guardada(self, ruc: str) -> None:
        """Lanza DomainValidationError si la empresa no puede firmar sin clave_firma: no tiene clave guardada o no
        hay llave configurada para usarla. No descifra la clave."""
        if self.resolver.resolver_empresa(ruc).firma_clave_cifrada is None:
            raise DomainValidationError("Se necesita la contraseña de la firma.")
        if not self.cifrador.habilitado:
            raise DomainValidationError(MENSAJE_SIN_LLAVE_PARA_USAR)

    def execute(self, dto: CreateXMLFacturasInput) -> Result[BatchOutput]:
        s = self.spec
        try:
            empresa = self.resolver.resolver_empresa(dto.scope.ruc)
            pendientes = self.repository.listar_por_estado(
                empresa.id, estados=("PENDIENTE",), clave_acceso=dto.clave_acceso
            )
            if not pendientes:
                return Result.ok(BatchOutput(message=f"no hay {s.plural} pendientes de generar XML"))

            clave_firma = self._clave(empresa, dto.clave_firma)
            p12 = self._descargar_firma(str(empresa.firma_elec))
            errores: list[dict] = []
            procesadas = 0
            for doc in pendientes:
                clave = doc.clave_acceso.valor
                try:
                    estab = self.establecimientos_repository.obtener(
                        id_empresa=empresa.id, establecimiento=doc.estab.valor
                    )
                    xml = s.generar_xml(self.xml_generator, doc, empresa, str(estab.direccion) if estab else None)
                    xml_firmado = self.xml_signer.sign(xml, p12, clave_firma)

                    ruta = s.ruta_enviadas.format(ruc=empresa.ruc, clave=clave)
                    self.file_storage.save_file(
                        b64=base64.b64encode(xml_firmado.encode("utf-8")).decode("utf-8"),
                        ruta=ruta,
                        mime_type="application/xml",
                    )
                    doc.xml_enviado = ruta
                    doc.estado_sri = EstadoSri("XML_GENERADO")
                    self.repository.actualizar_estado(doc)
                    procesadas += 1
                    self.logger.info(
                        f"{s.codigo}.xml.generado", f"XML firmado y guardado ({ruta})", modulo=s.codigo,
                        clave_acceso=clave, id_empresa=empresa.id, contexto={"ruta": ruta},
                    )
                except Exception as exc:
                    self.logger.error(
                        f"{s.codigo}.xml.error", f"Error al crear el XML: {exc}", modulo=s.codigo,
                        clave_acceso=clave, id_empresa=empresa.id, exc=exc,
                    )
                    errores.append({
                        "documento": doc.pk_cliente,
                        "error": f"Error al crear xml de {s.singular} {doc.secuencial.valor}: {exc}",
                    })

            self.logger.log(
                "warning" if errores else "info", f"{s.codigo}.xml.fin",
                f"XML: {procesadas} generado(s), {len(errores)} con error", modulo=s.codigo, id_empresa=empresa.id,
                contexto={"procesadas": procesadas, "errores": len(errores)},
            )
            return Result.ok(BatchOutput(message=f"XMLs de {s.plural} generados", processed=procesadas, errors=errores))
        except DomainValidationError as exc:
            # Un pedido que no se puede atender (sin clave, firma faltante, ...) no es una falla del sistema:
            # warning y sin traza.
            self.logger.warning(
                f"{s.codigo}.xml.rechazado", f"No se generaron los XML: {exc}", modulo=s.codigo
            )
            return Result.from_exception(exc)
        except Exception as exc:
            self.logger.error(f"{s.codigo}.xml.fallo", f"No se pudo generar los XML: {exc}", modulo=s.codigo, exc=exc)
            return Result.from_exception(exc)

    def _clave(self, empresa: Empresa, enviada: str | None) -> str:
        if enviada is not None:
            return enviada
        if empresa.firma_clave_cifrada is None:
            raise DomainValidationError("Se necesita la contraseña de la firma.")
        return self.cifrador.descifrar(empresa.firma_clave_cifrada)

    def _descargar_firma(self, ruta: str) -> bytes:
        archivo = self.file_storage.download_file(ruta)
        if archivo is None or not archivo.b64:
            raise DomainValidationError("No se encontró la firma electrónica de la empresa.")
        return base64.b64decode(archivo.b64)
