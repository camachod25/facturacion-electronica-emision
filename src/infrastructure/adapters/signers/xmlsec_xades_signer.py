from __future__ import annotations

import base64
import datetime
import hashlib

import xmlsec
from cryptography import x509
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    pkcs12,
)
from lxml import etree

from src.application.emision.ports.xml_signer import XMLSigner
from src.infrastructure.errors.infrastructure_errors import InfrastructureError

XADES_NS = "http://uri.etsi.org/01903/v1.3.2#"
DS_NS = xmlsec.constants.DSigNs
NSMAP = {"ds": DS_NS, "xades": XADES_NS}
ROOT_ID = "comprobante"


def _sha1_b64(data: bytes) -> str:
    return base64.b64encode(hashlib.sha1(data).digest()).decode("ascii")


class XmlsecXadesBesSigner(XMLSigner):
    """Firma XAdES-BES (enveloped, RSA-SHA1, EXCL-C14N) como exige el SRI."""

    def sign(self, xml: str, p12: bytes, password: str) -> str:
        try:
            key_pem, cert_pem, cert_der, cert = self._load_pkcs12(p12, password)
            doc = etree.ElementTree(etree.fromstring(xml.encode("utf-8")))
            root = doc.getroot()
            root.set("id", ROOT_ID)
            xmlsec.tree.add_ids(root, ["id", "Id", "ID"])

            sig = xmlsec.template.create(
                doc,
                c14n_method=xmlsec.constants.TransformExclC14N,
                sign_method=xmlsec.constants.TransformRsaSha1,
                ns="ds",
            )
            root.append(sig)

            ref_doc = xmlsec.template.add_reference(sig, xmlsec.constants.TransformSha1, uri=f"#{ROOT_ID}")
            xmlsec.template.add_transform(ref_doc, xmlsec.constants.TransformEnveloped)
            xmlsec.template.add_x509_data(xmlsec.template.ensure_key_info(sig))

            sp_id = self._signed_properties(sig, cert_der, cert)
            xmlsec.tree.add_ids(sig, ["Id", "ID", "id"])
            ref_sp = xmlsec.template.add_reference(sig, xmlsec.constants.TransformSha1, uri=f"#{sp_id}")
            xmlsec.template.add_transform(ref_sp, xmlsec.constants.TransformExclC14N)
            ref_sp.set("Type", "http://uri.etsi.org/01903#SignedProperties")

            ctx = xmlsec.SignatureContext()
            key = xmlsec.Key.from_memory(key_pem, xmlsec.KeyFormat.PEM, None)
            key.load_cert_from_memory(cert_pem, xmlsec.KeyFormat.CERT_PEM)
            ctx.key = key
            ctx.sign(sig)

            return etree.tostring(doc, encoding="utf-8", xml_declaration=True, pretty_print=False).decode("utf-8")
        except InfrastructureError:
            raise
        except Exception as exc:
            raise InfrastructureError(f"No se pudo firmar el XML: {exc}") from exc

    @staticmethod
    def _load_pkcs12(p12: bytes, password: str):
        try:
            key, cert, _chain = pkcs12.load_key_and_certificates(p12, password.encode("utf-8"))
        except ValueError as exc:
            raise InfrastructureError("La clave de la firma electrónica es incorrecta o el archivo no es válido.") from exc
        if key is None or cert is None:
            raise InfrastructureError("El .p12 no contiene llave y certificado.")
        return (
            key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()),
            cert.public_bytes(Encoding.PEM),
            cert.public_bytes(Encoding.DER),
            cert,
        )

    @staticmethod
    def _signed_properties(signature_node, cert_der: bytes, cert: x509.Certificate) -> str:
        ahora = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
        sig_id = signature_node.get("Id")
        if not sig_id:
            sig_id = f"Signature-{ahora}"
            signature_node.set("Id", sig_id)

        obj = etree.SubElement(signature_node, etree.QName(DS_NS, "Object"))
        qp = etree.SubElement(obj, etree.QName(XADES_NS, "QualifyingProperties"), nsmap=NSMAP)
        qp.set("Target", f"#{sig_id}")

        sp_id = f"SignedProperties-{ahora}"
        sp = etree.SubElement(qp, etree.QName(XADES_NS, "SignedProperties"))
        sp.set("Id", sp_id)

        ssp = etree.SubElement(sp, etree.QName(XADES_NS, "SignedSignatureProperties"))
        etree.SubElement(ssp, etree.QName(XADES_NS, "SigningTime")).text = (
            datetime.datetime.now(datetime.timezone.utc).astimezone().isoformat()
        )

        cert_el = etree.SubElement(
            etree.SubElement(ssp, etree.QName(XADES_NS, "SigningCertificate")), etree.QName(XADES_NS, "Cert")
        )
        digest = etree.SubElement(cert_el, etree.QName(XADES_NS, "CertDigest"))
        etree.SubElement(digest, etree.QName(DS_NS, "DigestMethod")).set(
            "Algorithm", "http://www.w3.org/2000/09/xmldsig#sha1"
        )
        etree.SubElement(digest, etree.QName(DS_NS, "DigestValue")).text = _sha1_b64(cert_der)

        issuer_serial = etree.SubElement(cert_el, etree.QName(XADES_NS, "IssuerSerial"))
        etree.SubElement(issuer_serial, etree.QName(DS_NS, "X509IssuerName")).text = cert.issuer.rfc4514_string()
        etree.SubElement(issuer_serial, etree.QName(DS_NS, "X509SerialNumber")).text = str(cert.serial_number)

        dof = etree.SubElement(
            etree.SubElement(sp, etree.QName(XADES_NS, "SignedDataObjectProperties")),
            etree.QName(XADES_NS, "DataObjectFormat"),
        )
        dof.set("ObjectReference", f"#{ROOT_ID}")
        etree.SubElement(dof, etree.QName(XADES_NS, "MimeType")).text = "text/xml"
        return sp_id
