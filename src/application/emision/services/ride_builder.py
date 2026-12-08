from __future__ import annotations

import base64
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.application.catalogos.ports.catalogos_repository import CatalogosRepository
from src.application.files.ports.barcode_creator import BarcodeCreator
from src.application.files.ports.file_storage import FileStorage
from src.application.files.ports.pdf_renderer import PDFRenderer
from src.application.files.ports.xml_to_context import XMLToContext
from src.domain.errors.domain_errors import DomainValidationError

logger = logging.getLogger(__name__)

_TEMPLATE_BY_COD_DOC = {
    "01": "template-01.html",  # factura
    "03": "template-03.html",  # liquidacion de compra
    "04": "template-04.html",  # nota de credito
    "05": "template-05.html",  # nota de debito
    "06": "template-06.html",  # guia de remision
    "07": "template-07.html",  # comprobante de retencion
}

# Etiquetas que siempre deben ser lista aunque el XML traiga una sola (la plantilla las recorre).
_FORCE_LIST_TAGS: dict[str, tuple[str, ...]] = {
    "01": ("totalImpuesto", "pago", "detalle", "impuesto", "campoAdicional"),
    "03": ("totalImpuesto", "pago", "detalle", "impuesto", "reembolsoDetalle", "detalleImpuesto", "campoAdicional"),
    "04": ("totalImpuesto", "detalle", "impuesto", "campoAdicional"),
    "05": ("impuesto", "pago", "motivo", "campoAdicional"),
    "06": ("destinatario", "detalle", "campoAdicional"),
    "07": ("docSustento", "impuestoDocSustento", "retencion", "pago", "campoAdicional", "reembolsoDetalle", "detalleImpuesto"),
}


def borrar_ride_guardado(file_storage: FileStorage, ruta_xml: str) -> None:
    """Borra el RIDE guardado de un XML (si existe), para que se regenere en la proxima descarga."""
    try:
        file_storage.delete_file(ruta=RideBuilder.ruta_ride(ruta_xml))
    except Exception:
        logger.debug("No habia RIDE guardado que borrar para %s", ruta_xml, exc_info=True)


@dataclass
class RideBuilder:
    """Arma el RIDE (PDF en base64) de cualquier comprobante autorizado a partir de su XML."""

    file_storage: FileStorage
    pdf_renderer: PDFRenderer
    xml_mapper: XMLToContext | None = None
    barcode_creator: BarcodeCreator | None = None
    catalogos_repository: CatalogosRepository | None = None

    @staticmethod
    def ruta_ride(ruta_xml: str) -> str:
        """Ruta donde se guarda el RIDE de un XML: la misma, con extension .pdf (`.../clave_aut.xml` -> `.pdf`)."""
        base = ruta_xml[:-4] if ruta_xml.lower().endswith(".xml") else ruta_xml
        return f"{base}.pdf"

    def build_desde_storage(self, ruta_xml: str, logo: str | None, clave_acceso: str) -> str:
        """RIDE de un XML guardado en el storage. Si ya se genero antes se entrega el guardado; si no, se arma,
        se guarda junto al XML y se entrega. Un fallo al leer o guardar el RIDE guardado no impide entregarlo."""
        ruta_pdf = self.ruta_ride(ruta_xml)
        try:
            guardado = self.file_storage.download_file(ruta=ruta_pdf)
            if guardado is not None and guardado.b64:
                return guardado.b64
        except Exception:
            logger.warning("No se pudo leer el RIDE guardado (%s); se genera de nuevo", ruta_pdf, exc_info=True)

        xml = self.file_storage.download_file(ruta=ruta_xml)
        if xml is None or not xml.b64:
            raise DomainValidationError("No se pudo obtener el XML para generar el RIDE.")
        ride_b64 = self.build(xml.b64, logo, clave_acceso)

        try:
            self.file_storage.save_file(b64=ride_b64, ruta=ruta_pdf, mime_type="application/pdf")
        except Exception:
            logger.warning("No se pudo guardar el RIDE en el storage (%s)", ruta_pdf, exc_info=True)
        return ride_b64

    def generar_si_falta(self, ruta_xml: str, logo: str | None, clave_acceso: str) -> bool:
        """Genera y guarda el RIDE solo si aun no esta guardado (sin descargarlo). True si lo genero."""
        if self.file_storage.exists(self.ruta_ride(ruta_xml)):
            return False
        self.build_desde_storage(ruta_xml, logo, clave_acceso)
        return True

    def build(self, xml_b64: str, logo: str | None, clave_acceso: str) -> str:
        if self.xml_mapper is None:
            raise DomainValidationError("No existe un mapper XML->context configurado.")

        parsed = self.xml_mapper.map_from_b64(xml_b64)
        force_tags = self._resolve_force_list_tags(parsed)
        if force_tags:
            parsed = self.xml_mapper.map_from_b64(xml_b64, force_lists=force_tags)

        template, context = self._build_ride_context(parsed)
        context["logo_base64"] = self._resolve_logo_b64(logo=logo)
        context["codbarras_base64"] = self._resolve_barcode_b64(clave_acceso)
        return self.pdf_renderer.render_pdf(template=template, context=context)

    def _build_ride_context(self, parsed_xml: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        autorizacion = self._autorizacion_node(parsed_xml)
        if not isinstance(autorizacion, dict):
            raise DomainValidationError("El XML no contiene el nodo 'autorizacion'.")

        comprobante = autorizacion.get("comprobante")
        if not isinstance(comprobante, dict) or not comprobante:
            raise DomainValidationError("El XML no contiene el comprobante interno.")

        doc_root = next(iter(comprobante))
        doc_data = comprobante[doc_root]
        if not isinstance(doc_data, dict):
            raise DomainValidationError("El comprobante interno no tiene una estructura valida.")

        info_tributaria = doc_data.get("infoTributaria", {})
        cod_doc = info_tributaria.get("codDoc")
        template = _TEMPLATE_BY_COD_DOC.get(str(cod_doc))
        if not template:
            raise DomainValidationError(f"No existe template para codDoc '{cod_doc}'.")

        self._enriquecer_catalogos(doc_data)

        context = {
            "datos": {
                doc_root: doc_data,
                "estado": autorizacion.get("estado"),
                "fecha_autorizacion": autorizacion.get("fechaAutorizacion"),
                "numero_autorizacion": autorizacion.get("numeroAutorizacion"),
                "ambiente_autorizacion": autorizacion.get("ambiente"),
            },
            "logo_base64": "",
            "codbarras_base64": "",
        }
        return template, context

    def _enriquecer_catalogos(self, doc_data: dict[str, Any]) -> None:
        if self.catalogos_repository is None:
            return

        info_tributaria = doc_data.get("infoTributaria")
        if isinstance(info_tributaria, dict):
            ambiente = info_tributaria.get("ambiente")
            if ambiente is not None:
                item = self.catalogos_repository.obtener("cat_ambientes", int(ambiente))
                if item is not None:
                    info_tributaria["ambiente"] = item.nombre.valor

            tipo_emision = info_tributaria.get("tipoEmision")
            if tipo_emision is not None:
                item = self.catalogos_repository.obtener("cat_tipo_emision", int(tipo_emision))
                if item is not None:
                    info_tributaria["tipoEmision"] = item.descripcion.valor

            cod_doc = info_tributaria.get("codDoc")
            if cod_doc is not None:
                item = self.catalogos_repository.obtener("cat_tipo_comprobantes", str(cod_doc))
                if item is not None:
                    info_tributaria["codDoc"] = item.nombre.valor

        self._replace_code_fields(doc_data)

    def _resolve_logo_b64(self, logo: str | None) -> str:
        if logo is not None:
            archivo = self.file_storage.download_file(ruta=logo)
            if archivo is not None and archivo.b64:
                return archivo.b64

        path = Path("media/logos/no-logo.png")
        if path.exists():
            return base64.b64encode(path.read_bytes()).decode("utf-8")
        return ""

    def _resolve_barcode_b64(self, clave_acceso: str) -> str:
        if self.barcode_creator is None:
            return ""
        try:
            return self.barcode_creator.create_code128_b64(clave_acceso)
        except Exception:
            return ""

    @staticmethod
    def _autorizacion_node(parsed_xml: dict[str, Any]) -> Any:
        """Nodo <autorizacion>, venga como raiz (recibidos) o dentro de <autorizaciones> (emitidos)."""
        autorizacion = parsed_xml.get("autorizacion")
        if autorizacion is None and isinstance(parsed_xml.get("autorizaciones"), dict):
            autorizacion = parsed_xml["autorizaciones"].get("autorizacion")
        return autorizacion

    @staticmethod
    def _resolve_force_list_tags(parsed_xml: dict[str, Any]) -> tuple[str, ...]:
        autorizacion = RideBuilder._autorizacion_node(parsed_xml)
        if not isinstance(autorizacion, dict):
            return ()
        comprobante = autorizacion.get("comprobante")
        if not isinstance(comprobante, dict) or not comprobante:
            return ()
        doc_root = next(iter(comprobante))
        doc_data = comprobante.get(doc_root)
        if not isinstance(doc_data, dict):
            return ()
        info_tributaria = doc_data.get("infoTributaria")
        if not isinstance(info_tributaria, dict):
            return ()
        cod_doc = str(info_tributaria.get("codDoc", "")).strip()
        return _FORCE_LIST_TAGS.get(cod_doc, ())

    def _replace_code_fields(self, node: Any) -> None:
        if isinstance(node, list):
            for child in node:
                self._replace_code_fields(child)
            return

        if not isinstance(node, dict):
            return

        for key, value in list(node.items()):
            if isinstance(value, (dict, list)):
                self._replace_code_fields(value)
                continue

            if value is None:
                continue

            if key in {"tipoIdentificacion", "tipoIdentificacionComprador", "tipoIdSujetoRetenido"}:
                item = self.catalogos_repository.obtener("cat_tipo_identificacion", str(value))
                if item is not None:
                    node[key] = item.nombre.valor
            elif key == "ambiente":
                try:
                    item = self.catalogos_repository.obtener("cat_ambientes", int(value))
                    if item is not None:
                        node[key] = item.nombre.valor
                except Exception:
                    continue
            elif key == "tipoEmision":
                try:
                    item = self.catalogos_repository.obtener("cat_tipo_emision", int(value))
                    if item is not None:
                        node[key] = item.descripcion.valor
                except Exception:
                    continue
            elif key == "formaPago":
                item = self.catalogos_repository.obtener("cat_formas_pago", str(value))
                if item is not None:
                    node[key] = item.nombre.valor
            elif key == "codigoPorcentaje":
                try:
                    item = self.catalogos_repository.obtener("cat_tarifa_iva", int(value))
                    if item is not None:
                        node[key] = item.descripcion.valor
                except Exception:
                    continue
