"""Fixtures compartidos para los tests de emision de facturas."""
from __future__ import annotations

import base64
from datetime import datetime

from src.application.emision.ports.sri_comprobantes_gateway import (
    AutorizacionResult,
    RecepcionResult,
    SRIComprobantesGateway,
)
from src.application.emision.ports.xml_signer import XMLSigner
from src.application.emision.services.empresa_resolver import EmpresaResolver
from src.application.emision.services.documento_archivos import DocumentoArchivos
from src.application.emision.services.ride_builder import RideBuilder
from src.application.mail.ports.mail_sender import MailSender
from src.composition.emision_factory import EmisionDeps, build_documento_services
from src.application.emision.specs import FACTURA
from src.application.empresas.dtos.upsert_empresas_dto import UpsertEmpresaInput
from src.application.empresas.use_cases.upsert_empresa import UpsertEmpresaUseCase
from src.application.files.ports.file_storage import FileStorage
from src.application.logs.ports.activity_logger import NullActivityLogger
from src.domain.files.entities.file import File
from src.infrastructure.adapters.generators.etree_xml import EtreeXMLGenerator
from src.infrastructure.adapters.generators.sri_clave_acceso import SRIClaveAcceso
from src.infrastructure.persistence.in_memory.in_memory_emision_repository import InMemoryDocumentoRepository
from src.infrastructure.persistence.in_memory.in_memory_repository import (
    InMemoryEmpresasRepository,
    InMemoryEstablecimientosRepository,
    InMemoryPuntosEmisionRepository,
)

RUC_EMPRESA = "1790011674001"


class FakeFileStorage(FileStorage):
    def __init__(self) -> None:
        self.files: dict[str, tuple[str, str]] = {}

    def save_file(self, b64: str, ruta: str, mime_type: str) -> None:
        self.files[ruta] = (b64, mime_type)

    def download_file(self, ruta: str):
        if ruta not in self.files:
            return None
        b64, mime = self.files[ruta]
        return File(ruta=ruta, nombre=ruta.rsplit("/", 1)[-1], mime_type=mime, b64=b64)

    def delete_file(self, ruta: str) -> None:
        self.files.pop(ruta, None)


class FakeSigner(XMLSigner):
    def __init__(self) -> None:
        self.calls: list[tuple[str, bytes, str]] = []

    def sign(self, xml: str, p12: bytes, password: str) -> str:
        self.calls.append((xml, p12, password))
        return xml.replace("</factura>", '<ds:Signature xmlns:ds="http://www.w3.org/2000/09/xmldsig#"/></factura>')


class FakeSri(SRIComprobantesGateway):
    def __init__(self) -> None:
        self.recepcion = RecepcionResult("RECIBIDA", "OK")
        self.autorizacion = AutorizacionResult(
            "AUTORIZADO", "2025-01-02T10:00:00-05:00", "<autorizaciones><autorizacion/></autorizaciones>", "OK"
        )
        self.enviados: list[tuple[str, int]] = []
        self.consultados: list[tuple[str, int]] = []

    def enviar(self, xml_b64: str, ambiente: int) -> RecepcionResult:
        self.enviados.append((xml_b64, ambiente))
        return self.recepcion

    def autorizar(self, clave_acceso: str, ambiente: int) -> AutorizacionResult:
        self.consultados.append((clave_acceso, ambiente))
        return self.autorizacion


def factura_payload(**overrides) -> dict:
    """Payload de /recibir con el formato del API anterior (precio_total_sin_impuesto en singular)."""
    payload = {
        "ambiente": 1,
        "tipo_emision": 1,
        "cod_doc": "01",
        "estab": "001",
        "pto_emi": "002",
        "secuencial": "000000015",
        "fecha_emision": "2025-01-02",
        "tipo_id_comprador": "05",
        "razon_social_comprador": "María Pérez",
        "id_comprador": "0102030405",
        "direccion_comprador": "Av. Principal 123",
        "telefono_comprador": "0999999999",
        "correo_comprador": "maria@example.com",
        "pk_cliente": "PK-15",
        "propina": 0,
        "moneda": "DOLAR",
        "pagos": [{"forma_pago": "01", "total": 11.5}],
        "detalles": [
            {
                "codigo_principal": "PROD-1",
                "descripcion": "Producto de prueba",
                "cantidad": 1,
                "precio_unitario": 10,
                "descuento": 0,
                "precio_total_sin_impuesto": 10,
                "impuestos": [
                    {"codigo": 2, "codigo_porcentaje": 4, "tarifa": 15, "base_imponible": 10, "valor": 1.5}
                ],
                "detalles_adicionales": [{"nombre": "Color", "valor": "Rojo"}],
            }
        ],
        "info_adicional": [{"nombre": "Observacion", "valor": "Gracias"}],
    }
    payload.update(overrides)
    return payload


class _NoMail(MailSender):
    def send_mail(self, mail, template, logo, context=None):
        raise AssertionError("este test no esperaba enviar correo")


class _NoExporter:
    def to_xlsx(self, columns, rows, sheet_name):
        raise AssertionError("este test no esperaba exportar")


class Emision:
    """Conjunto de use cases de emision armados con repositorios en memoria y fakes."""

    def __init__(self, logger=None, ride_builder=None, mail_sender=None, exporter=None, spec=FACTURA, repo_cls=None, xml_generator=None) -> None:
        logger = logger or NullActivityLogger()
        self.empresas = InMemoryEmpresasRepository()
        self.estabs = InMemoryEstablecimientosRepository()
        self.ptos = InMemoryPuntosEmisionRepository()
        self.spec = spec
        self.facturas = (repo_cls or InMemoryDocumentoRepository)(empresas={})
        self.repo = self.facturas
        self.storage = FakeFileStorage()
        self.signer = FakeSigner()
        self.sri = FakeSri()

        empresa = UpsertEmpresaUseCase(repository=self.empresas).execute(
            UpsertEmpresaInput(
                id=None, ruc=RUC_EMPRESA, razon_social="EMPRESA DE PRUEBA S.A.",
                direccion_matriz="Matriz 1", firma_elec="/firmas/empresa.p12", logo="/logos/empresa.png",
                nombre_comercial="PRUEBA", obligado_contabilidad="SI",
            )
        ).unwrap()
        self.id_empresa = empresa.id
        self.facturas.empresas[self.id_empresa] = (RUC_EMPRESA, "EMPRESA DE PRUEBA S.A.")
        self.storage.save_file(base64.b64encode(b"p12-bytes").decode(), "/firmas/empresa.p12", "application/x-pkcs12")

        self.resolver = EmpresaResolver(empresas_repository=self.empresas)
        self.mail = mail_sender or _NoMail()
        self.ride_builder = ride_builder or RideBuilder(file_storage=self.storage, pdf_renderer=None)
        if self.ride_builder.file_storage is None:  # los RIDE falsos de las pruebas guardan en el mismo storage
            self.ride_builder.file_storage = self.storage
        deps = EmisionDeps(
            resolver=self.resolver, empresas_repository=self.empresas, establecimientos_repository=self.estabs,
            puntos_emision_repository=self.ptos, clave_acceso_generator=SRIClaveAcceso(),
            xml_generator=xml_generator or EtreeXMLGenerator(), xml_signer=self.signer, sri_gateway=self.sri,
            file_storage=self.storage, mail_sender=self.mail,
            archivos=DocumentoArchivos(
                file_storage=self.storage, ride_builder=self.ride_builder, empresas_repository=self.empresas
            ),
            exporter=exporter or _NoExporter(), logger=logger,
        )
        self.services = build_documento_services(spec, self.facturas, deps)
        self.receive = self.services.receive
        self.create_xml = self.services.create_xml
        self.send_sri = self.services.send_sri
        self.authorize = self.services.authorize


def fecha(texto: str) -> datetime:
    return datetime.fromisoformat(texto)


def nota_credito_payload(**overrides) -> dict:
    """Payload de /recibir de notas de credito (formato del API anterior)."""
    payload = {
        "ambiente": 1,
        "tipo_emision": 1,
        "cod_doc": "04",
        "estab": "001",
        "pto_emi": "002",
        "secuencial": "000000007",
        "fecha_emision": "2025-01-10",
        "tipo_id_comprador": "05",
        "razon_social_comprador": "María Pérez",
        "id_comprador": "0102030405",
        "direccion_comprador": "Av. Principal 123",
        "telefono_comprador": "0999999999",
        "correo_comprador": "maria@example.com",
        "pk_cliente": "NC-7",
        "moneda": "DOLAR",
        "cod_doc_modificado": "01",
        "num_doc_modificado": "001-002-000000015",
        "fecha_emision_doc_sustento": "2025-01-02",
        "motivo": "Devolución de mercadería",
        "detalles": [
            {
                "codigo_interno": "PROD-1",
                "codigo_adicional": "AUX-1",
                "descripcion": "Producto devuelto",
                "cantidad": 1,
                "precio_unitario": 10,
                "descuento": 0,
                "precio_total_sin_impuesto": 10,
                "impuestos": [
                    {"codigo": 2, "codigo_porcentaje": 4, "tarifa": 15, "base_imponible": 10, "valor": 1.5}
                ],
                "detalles_adicionales": [{"nombre": "Color", "valor": "Rojo"}],
            }
        ],
        "info_adicional": [{"nombre": "Observacion", "valor": "Gracias"}],
    }
    payload.update(overrides)
    return payload


def nota_debito_payload(**overrides) -> dict:
    """Payload de /recibir de notas de debito (formato del API anterior)."""
    payload = {
        "ambiente": 1,
        "tipo_emision": 1,
        "cod_doc": "05",
        "estab": "001",
        "pto_emi": "002",
        "secuencial": "000000003",
        "fecha_emision": "2025-01-15",
        "tipo_id_comprador": "05",
        "razon_social_comprador": "María Pérez",
        "id_comprador": "0102030405",
        "direccion_comprador": "Av. Principal 123",
        "telefono_comprador": "0999999999",
        "correo_comprador": "maria@example.com",
        "pk_cliente": "ND-3",
        "cod_doc_modificado": "01",
        "num_doc_modificado": "001-002-000000015",
        "fecha_emision_doc_sustento": "2025-01-02",
        "impuestos": [{"codigo": 2, "codigo_porcentaje": 4, "tarifa": 15, "base_imponible": 10, "valor": 1.5}],
        "motivos": [{"razon": "Intereses de mora", "valor": 10}],
        "pagos": [{"forma_pago": "01", "total": 11.5}],
        "info_adicional": [{"nombre": "Observacion", "valor": "Gracias"}],
    }
    payload.update(overrides)
    return payload


def liquidacion_payload(**overrides) -> dict:
    """Payload de /recibir de liquidaciones de compra (formato del API anterior)."""
    payload = {
        "ambiente": 1,
        "tipo_emision": 1,
        "cod_doc": "03",
        "estab": "001",
        "pto_emi": "002",
        "secuencial": "000000004",
        "fecha_emision": "2025-01-20",
        "tipo_id_proveedor": "05",
        "razon_social_proveedor": "Proveedor Pérez",
        "id_proveedor": "0102030405",
        "direccion_proveedor": "Calle 1",
        "telefono_proveedor": "0988888888",
        "correo_proveedor": "proveedor@example.com",
        "pk_cliente": "LIQ-4",
        "propina": 0,
        "moneda": "DOLAR",
        "pagos": [{"forma_pago": "01", "total": 11.5}],
        "detalles": [
            {
                "codigo_principal": "SERV-1",
                "descripcion": "Servicio contratado",
                "cantidad": 1,
                "precio_unitario": 10,
                "descuento": 0,
                "precio_total_sin_impuesto": 10,
                "impuestos": [
                    {"codigo": 2, "codigo_porcentaje": 4, "tarifa": 15, "base_imponible": 10, "valor": 1.5}
                ],
                "detalles_adicionales": [{"nombre": "Color", "valor": "Rojo"}],
            }
        ],
        "info_adicional": [{"nombre": "Observacion", "valor": "Gracias"}],
    }
    payload.update(overrides)
    return payload


def retencion_payload(**overrides) -> dict:
    """Payload de /recibir de comprobantes de retencion (formato del API anterior)."""
    payload = {
        "ambiente": 1,
        "tipo_emision": 1,
        "cod_doc": "07",
        "estab": "001",
        "pto_emi": "002",
        "secuencial": "000000005",
        "fecha_emision": "2025-01-25",
        "tipo_id_sujeto_retenido": "05",
        "tipo_sujeto_retenido": "01",
        "tipo_rel": "NO",
        "razon_social_sujeto_retenido": "Proveedor Pérez",
        "id_sujeto_retenido": "0102030405",
        "direccion_sujeto_retenido": "Calle 1",
        "telefono_sujeto_retenido": "0988888888",
        "correo_sujeto_retenido": "proveedor@example.com",
        "periodo_fiscal": "01/2025",
        "pk_cliente": "RET-5",
        "docs_sustento": [
            {
                "cod_sustento": "01",
                "cod_doc_sustento": "01",
                "num_doc_sustento": "001-001-000000123",
                "fecha_emision_doc_sustento": "2025-01-20",
                "fecha_registro_fiscal": "2025-01-21",
                "num_aut_doc_sustento": "1" * 49,
                "pago_ext_loc": "01",
                "impuestos_doc_sustento": [
                    {"codigo": 2, "codigo_porcentaje": 4, "base_imponible": 100, "tarifa": 15, "valor": 15}
                ],
                "retenciones": [
                    {"codigo": 1, "codigo_retencion": "312", "base_imponible": 100, "porcentaje_retener": 1.75,
                     "valor_retenido": 1.75},
                    {"codigo": 2, "codigo_retencion": "9", "base_imponible": 15, "porcentaje_retener": 30,
                     "valor_retenido": 4.5},
                ],
                "pagos": [{"forma_pago": "01", "total": 115}],
            }
        ],
        "info_adicional": [{"nombre": "Observacion", "valor": "Gracias"}],
    }
    payload.update(overrides)
    return payload


def guia_remision_payload(**overrides) -> dict:
    """Payload de /recibir de guias de remision (formato del API anterior)."""
    payload = {
        "ambiente": 1,
        "tipo_emision": 1,
        "cod_doc": "06",
        "estab": "001",
        "pto_emi": "002",
        "secuencial": "000000006",
        "fecha_emision": "2025-01-12",
        "dir_partida": "Bodega Central, Quito",
        "tipo_id_transportista": "05",
        "razon_social_transportista": "Transportes Veloz",
        "ruc_transportista": "0102030405",
        "direccion_transportista": "Calle 10",
        "telefono_transportista": "0977777777",
        "correo_transportista": "transporte@example.com",
        "fecha_ini_transporte": "2025-01-12",
        "fecha_fin_transporte": "2025-01-13",
        "placa": "ABC1234",
        "pk_cliente": "GR-6",
        "destinatarios": [
            {
                "id_destinatario": "0999999999",
                "razon_social_destinatario": "Cliente Final",
                "dir_destinatario": "Av. Amazonas 100",
                "motivo_traslado": "Venta",
                "cod_doc_sustento": "01",
                "num_doc_sustento": "001-002-000000015",
                "num_aut_doc_sustento": "1" * 49,
                "fecha_emision_doc_sustento": "2025-01-02",
                "detalles": [
                    {
                        "codigo_interno": "PROD-1",
                        "codigo_adicional": "AUX-1",
                        "descripcion": "Producto despachado",
                        "cantidad": 3,
                        "detalles_adicionales": [{"nombre": "Lote", "valor": "L-9"}],
                    }
                ],
            }
        ],
        "info_adicional": [{"nombre": "Observacion", "valor": "Gracias"}],
    }
    payload.update(overrides)
    return payload
