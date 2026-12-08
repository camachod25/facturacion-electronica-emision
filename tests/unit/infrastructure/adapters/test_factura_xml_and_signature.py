from __future__ import annotations

import datetime
import logging
from dataclasses import replace
from pathlib import Path

import pytest
import xmlsec
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID
from lxml import etree

from src.application.emision.dtos.factura.upsert_factura_dto import UpsertFacturaInput
from src.domain.empresas.value_objects.regimen_texto import RegimenEmpresa
from src.infrastructure.adapters.generators.etree_xml import EtreeXMLGenerator
from src.infrastructure.adapters.signers.xmlsec_xades_signer import XmlsecXadesBesSigner
from src.infrastructure.errors.infrastructure_errors import InfrastructureError
from tests.helpers.emision_fixtures import RUC_EMPRESA, Emision, factura_payload

XSD = Path(__file__).resolve().parents[4] / "context" / "schemas" / "factura" / "factura_V1.1.0.xsd"


def _factura(em: Emision, **overrides):
    payload = factura_payload(**overrides)
    return UpsertFacturaInput.from_payload(payload, empresa=em.id_empresa).to_domain("1" * 49)


def _xml(em: Emision, **overrides) -> str:
    factura = _factura(em, **overrides)
    empresa = em.empresas.obtener(id=em.id_empresa)
    return EtreeXMLGenerator().generate_factura(factura, empresa, "Sucursal Norte")


# El XSD del SRI importa xmldsig-core-schema.xsd (no incluido en el repo): se reemplaza por un stub
# que acepta cualquier contenido en ds:Signature. El resto del esquema se valida tal cual.
_XMLDSIG_STUB = b"""<?xml version="1.0"?>
<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:ds="http://www.w3.org/2000/09/xmldsig#"
           targetNamespace="http://www.w3.org/2000/09/xmldsig#" elementFormDefault="qualified">
  <xs:element name="Signature">
    <xs:complexType><xs:sequence><xs:any processContents="skip" minOccurs="0" maxOccurs="unbounded"/></xs:sequence>
      <xs:anyAttribute processContents="skip"/></xs:complexType>
  </xs:element>
</xs:schema>"""


def _validar_xsd(xml: str, tmp_path: Path | None = None) -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as carpeta:
        (Path(carpeta) / "xmldsig-core-schema.xsd").write_bytes(_XMLDSIG_STUB)
        destino = Path(carpeta) / "factura.xsd"
        destino.write_bytes(XSD.read_bytes())
        schema = etree.XMLSchema(etree.parse(str(destino)))
    schema.assertValid(etree.fromstring(xml.encode("utf-8")))


@pytest.mark.unit
def test_xml_factura_es_valido_contra_el_xsd_del_sri() -> None:
    _validar_xsd(_xml(Emision()))


@pytest.mark.unit
def test_xml_factura_con_varios_impuestos_pagos_y_retenciones_valida_xsd() -> None:
    em = Emision()
    payload = factura_payload()
    payload["detalles"].append(
        {
            "codigo_principal": "PROD-2", "codigo_auxiliar": "AUX", "descripcion": "Exento",
            "cantidad": 2.5, "precio_unitario": 4, "descuento": 1,
            "precio_total_sin_impuesto": 9,
            "impuestos": [{"codigo": 2, "codigo_porcentaje": 0, "tarifa": 0, "base_imponible": 9, "valor": 0}],
        }
    )
    payload["pagos"] = [{"forma_pago": "01", "total": 10}, {"forma_pago": "20", "total": 9.5, "plazo": 30, "unidad_tiempo": "dias"}]
    payload["retenciones"] = [{"codigo": 4, "codigo_porcentaje": "312", "tarifa": 1.75, "valor": 0.2}]
    payload["propina"] = 0.5
    factura = UpsertFacturaInput.from_payload(payload, empresa=em.id_empresa).to_domain("1" * 49)
    xml = EtreeXMLGenerator().generate_factura(factura, em.empresas.obtener(id=em.id_empresa), None)
    _validar_xsd(xml)

    doc = etree.fromstring(xml.encode())
    assert doc.findtext("infoFactura/totalSinImpuestos") == "19.00"
    assert doc.findtext("infoFactura/totalDescuento") == "1.00"
    assert doc.findtext("infoFactura/importeTotal") == "21.00"  # 19 + 1.5 IVA + 0.5 propina
    totales = {
        (t.findtext("codigoPorcentaje")): (t.findtext("baseImponible"), t.findtext("valor"))
        for t in doc.findall("infoFactura/totalConImpuestos/totalImpuesto")
    }
    assert totales == {"4": ("10.00", "1.50"), "0": ("9.00", "0.00")}


@pytest.mark.unit
def test_xml_factura_contenido_clave() -> None:
    em = Emision()
    doc = etree.fromstring(_xml(em).encode())
    assert doc.get("id") == "comprobante" and doc.get("version") == "1.1.0"
    assert doc.findtext("infoTributaria/ruc") == RUC_EMPRESA
    assert doc.findtext("infoTributaria/codDoc") == "01"
    assert doc.findtext("infoTributaria/nombreComercial") == "PRUEBA"
    assert doc.findtext("infoFactura/fechaEmision") == "02/01/2025"
    assert doc.findtext("infoFactura/dirEstablecimiento") == "Sucursal Norte"
    assert doc.findtext("infoFactura/obligadoContabilidad") == "SI"
    assert doc.findtext("detalles/detalle/cantidad") == "1.000000"
    campos = {c.get("nombre"): c.text for c in doc.findall("infoAdicional/campoAdicional")}
    assert campos == {"Email": "maria@example.com", "Telefono": "0999999999", "Observacion": "Gracias"}
    assert doc.find("detalles/detalle/detallesAdicionales/detAdicional").attrib == {"nombre": "Color", "valor": "Rojo"}


@pytest.mark.unit
def test_xml_omite_los_opcionales_ausentes() -> None:
    em = Emision()
    xml = _xml(em, direccion_comprador=None, telefono_comprador=None, moneda=None, guia_remision=None)
    doc = etree.fromstring(xml.encode())
    for ruta in ("infoFactura/direccionComprador", "infoFactura/moneda", "infoFactura/guiaRemision"):
        assert doc.find(ruta) is None
    _validar_xsd(xml)


def _p12(password: str = "clave123") -> bytes:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    nombre = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "FIRMA DE PRUEBA")])
    ahora = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(nombre).issuer_name(nombre).public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(ahora - datetime.timedelta(days=1)).not_valid_after(ahora + datetime.timedelta(days=30))
        .sign(key, hashes.SHA256())
    )
    return pkcs12.serialize_key_and_certificates(
        b"firma", key, cert, None, serialization.BestAvailableEncryption(password.encode())
    )


@pytest.mark.unit
def test_firma_xades_bes_es_valida_y_conserva_el_xsd() -> None:
    em = Emision()
    p12 = _p12()
    firmado = XmlsecXadesBesSigner().sign(_xml(em), p12, "clave123")

    doc = etree.fromstring(firmado.encode("utf-8"))
    ns = {"ds": "http://www.w3.org/2000/09/xmldsig#", "xades": "http://uri.etsi.org/01903/v1.3.2#"}
    assert doc.find("ds:Signature", ns) is not None
    assert doc.find("ds:Signature/ds:Object/xades:QualifyingProperties", ns) is not None
    assert doc.findall("ds:Signature/ds:SignedInfo/ds:Reference", ns)[0].get("URI") == "#comprobante"

    # verificacion criptografica de la firma
    xmlsec.tree.add_ids(doc, ["id"])
    sig = xmlsec.tree.find_node(doc, xmlsec.constants.NodeSignature)
    xmlsec.tree.add_ids(sig, ["Id"])
    ctx = xmlsec.SignatureContext()
    ctx.key = xmlsec.Key.from_memory(
        pkcs12.load_key_and_certificates(p12, b"clave123")[1].public_bytes(serialization.Encoding.PEM),
        xmlsec.KeyFormat.CERT_PEM,
    )
    ctx.verify(sig)  # lanza si no es valida

    # alterar el contenido invalida la firma
    doc.find("infoFactura/importeTotal").text = "999.00"
    with pytest.raises(xmlsec.Error):
        ctx.verify(xmlsec.tree.find_node(doc, xmlsec.constants.NodeSignature))


@pytest.mark.unit
def test_firma_con_clave_incorrecta_lanza_error_claro() -> None:
    with pytest.raises(InfrastructureError, match="clave de la firma"):
        XmlsecXadesBesSigner().sign(_xml(Emision()), _p12("buena"), "mala")


def _campos(xml: str) -> list[tuple[str, str]]:
    return [(c.get("nombre"), c.text) for c in etree.fromstring(xml.encode()).findall("infoAdicional/campoAdicional")]


def _xml_con_proveedor(em: Emision, ruc: str | None, **overrides) -> str:
    factura = _factura(em, **overrides)
    empresa = em.empresas.obtener(id=em.id_empresa)
    return EtreeXMLGenerator(ruc_proveedor=ruc).generate_factura(factura, empresa, None)


@pytest.mark.unit
def test_ruc_proveedor_va_al_final_de_la_info_adicional() -> None:
    campos = _campos(_xml_con_proveedor(Emision(), "0999999999001"))

    assert campos[-1] == ("RUC Proveedor", "0999999999001")
    assert campos[:-1] == [("Email", "maria@example.com"), ("Telefono", "0999999999"), ("Observacion", "Gracias")]


@pytest.mark.unit
def test_ruc_proveedor_enviado_por_el_cliente_se_reemplaza_por_el_configurado() -> None:
    campos = _campos(_xml_con_proveedor(
        Emision(), "0999999999001", info_adicional=[{"nombre": "ruc proveedor", "valor": "1111111111111"}],
    ))

    assert [v for n, v in campos if n.lower() == "ruc proveedor"] == ["0999999999001"]


@pytest.mark.unit
def test_ruc_proveedor_tiene_prioridad_sobre_el_tope_de_15_campos() -> None:
    extras = [{"nombre": f"Campo{i}", "valor": "x"} for i in range(20)]
    campos = _campos(_xml_con_proveedor(Emision(), "0999999999001", info_adicional=extras))

    assert len(campos) == 15
    assert campos[-1] == ("RUC Proveedor", "0999999999001")


@pytest.mark.unit
def test_sin_ruc_proveedor_la_info_adicional_no_cambia() -> None:
    assert "RUC Proveedor" not in [n for n, _ in _campos(_xml_con_proveedor(Emision(), None))]


def _xml_con_regimen(regimen: str | None, ruc_proveedor: str | None = "0999999999001", **overrides) -> str:
    em = Emision()
    empresa = em.empresas.obtener(id=em.id_empresa)
    empresa = replace(empresa, regimen=RegimenEmpresa(regimen) if regimen else None)
    factura = _factura(em, **overrides)
    return EtreeXMLGenerator(ruc_proveedor=ruc_proveedor).generate_factura(factura, empresa, None)


@pytest.mark.unit
def test_regimen_aparece_antes_del_ruc_proveedor() -> None:
    campos = _campos(_xml_con_regimen("Negocio Popular"))

    assert [n for n, _ in campos] == ["Email", "Telefono", "Observacion", "Régimen", "RUC Proveedor"]
    assert ("Régimen", "Negocio Popular") in campos


@pytest.mark.unit
def test_sin_regimen_no_hay_campo() -> None:
    assert "Régimen" not in [n for n, _ in _campos(_xml_con_regimen(None))]


@pytest.mark.unit
def test_regimen_se_omite_con_aviso_si_ya_hay_14_campos_del_cliente(caplog) -> None:
    extras = [{"nombre": f"Campo{i}", "valor": "x"} for i in range(20)]
    with caplog.at_level(logging.WARNING):
        campos = _campos(_xml_con_regimen("Negocio Popular", info_adicional=extras))

    assert len(campos) == 15
    assert "Régimen" not in [n for n, _ in campos]
    assert campos[-1] == ("RUC Proveedor", "0999999999001")
    assert any(r.levelno == logging.WARNING for r in caplog.records)


@pytest.mark.unit
def test_regimen_sin_ruc_proveedor_configurado() -> None:
    campos = _campos(_xml_con_regimen("Negocio Popular", ruc_proveedor=None))
    assert campos[-1] == ("Régimen", "Negocio Popular")

    extras = [{"nombre": f"Campo{i}", "valor": "x"} for i in range(12)]  # con Email y Telefono: 14
    campos = _campos(_xml_con_regimen("Negocio Popular", ruc_proveedor=None, info_adicional=extras))
    assert len(campos) == 15
    assert campos[-1] == ("Régimen", "Negocio Popular")
