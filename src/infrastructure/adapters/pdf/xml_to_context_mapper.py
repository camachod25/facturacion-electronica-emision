from __future__ import annotations

import base64
from typing import Any

import xmltodict
from src.application.files.ports.xml_to_context import XMLToContext


class XMLToContextMapper(XMLToContext):
    """Convierte XML a dict preservando nombres de etiquetas."""

    def map_from_b64(self, xml_b64: str, force_lists: tuple[str, ...] = ()) -> dict[str, Any]:
        xml_text = base64.b64decode(xml_b64).decode("utf-8")
        return self.map_from_xml(xml_text, force_lists)

    def map_from_xml(self, xml_text: str, force_lists: tuple[str, ...] = ()) -> dict[str, Any]:
        result = self._parse_xml(xml_text, force_lists)

        root_key = next(iter(result), None)
        if not root_key or not isinstance(result[root_key], dict):
            return result

        # El SRI entrega <autorizacion> (descarga de recibidos) o <autorizaciones><autorizacion> (emitidos);
        # en ambos casos el comprobante viene como XML escapado dentro de <comprobante>.
        nodo = result[root_key]
        if root_key == "autorizaciones" and isinstance(nodo.get("autorizacion"), dict):
            nodo = nodo["autorizacion"]

        comprobante_value = nodo.get("comprobante")
        if isinstance(comprobante_value, str):
            inner_xml = comprobante_value.strip()
            if inner_xml:
                nodo["comprobante"] = self._parse_xml(inner_xml, force_lists)

        return result

    @staticmethod
    def _parse_xml(xml_text: str, force_lists: tuple[str, ...]) -> dict[str, Any]:
        parsed = xmltodict.parse(
            xml_text,
            process_namespaces=False,
            disable_entities=True,
            strip_whitespace=True,
            attr_prefix="@",
            cdata_key="#text",
            dict_constructor=dict,
            force_list=force_lists
        )
        if isinstance(parsed, dict):
            return parsed
        return {"value": parsed}
