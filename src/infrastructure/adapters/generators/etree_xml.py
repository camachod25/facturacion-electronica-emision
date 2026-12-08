from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from decimal import ROUND_HALF_UP, Decimal

from src.application.emision.ports.xml_generator import XMLGenerator
from src.domain.emision.entities.factura import Factura
from src.domain.empresas.entities.empresa import Empresa

_VERSION_FACTURA = "1.1.0"
_VERSION_NOTA_CREDITO = "1.1.0"
_VERSION_NOTA_DEBITO = "1.0.0"
_VERSION_LIQUIDACION = "1.1.0"
_VERSION_RETENCION = "2.0.0"
_VERSION_GUIA = "1.1.0"
_MAX_DETALLES_ADICIONALES = 3
_MAX_TEXTO = 300
_MAX_INFO_ADICIONAL = 15
_NOMBRE_REGIMEN = "Régimen"
_log = logging.getLogger(__name__)
_NOMBRE_RUC_PROVEEDOR = "RUC Proveedor"


def _v(valor):
    """Valor primitivo de un value object (o el mismo valor si ya es primitivo)."""
    return getattr(valor, "valor", valor)


def _dec(valor, quant: str = "0.01") -> Decimal | None:
    if valor is None:
        return None
    return Decimal(str(valor)).quantize(Decimal(quant), rounding=ROUND_HALF_UP)


def _txt(parent: ET.Element, nombre: str, valor) -> ET.Element | None:
    """Agrega el elemento solo si el valor no es None (los opcionales del XSD se omiten)."""
    if valor is None:
        return None
    el = ET.SubElement(parent, nombre)
    el.text = str(valor)
    return el


def _num_doc(valor: str, con_guiones: bool) -> str:
    """Numero de documento sustento: las notas lo piden como 001-001-000000001 y la retencion como 15 digitos."""
    digitos = valor.replace("-", "")
    if con_guiones and len(digitos) == 15:
        return f"{digitos[:3]}-{digitos[3:6]}-{digitos[6:]}"
    return digitos if not con_guiones else valor


def _tarifa_entera(valor) -> str:
    tarifa = _dec(valor)
    return str(int(tarifa)) if tarifa == tarifa.to_integral_value() else str(tarifa)


def _fecha(d) -> str | None:
    return d.strftime("%d/%m/%Y") if d else None


def _total_con_impuestos(inf: ET.Element, doc, con_tarifa: bool = True) -> None:
    tci = ET.SubElement(inf, "totalConImpuestos")
    for (codigo, codigo_porcentaje), datos in doc.total_impuestos().items():
        ti = ET.SubElement(tci, "totalImpuesto")
        _txt(ti, "codigo", codigo)
        _txt(ti, "codigoPorcentaje", codigo_porcentaje)
        _txt(ti, "baseImponible", _dec(datos["base"]))
        if con_tarifa and datos["tarifa"] is not None:
            _txt(ti, "tarifa", _dec(datos["tarifa"]))
        _txt(ti, "valor", _dec(datos["valor"]))


class EtreeXMLGenerator(XMLGenerator):
    """Genera el XML de comprobantes segun los XSD del SRI usando ElementTree.

    `ruc_proveedor` (RUC del proveedor del sistema de facturacion) se agrega a la infoAdicional de todos los
    comprobantes; vacio = no se agrega.
    """

    def __init__(self, ruc_proveedor: str | None = None) -> None:
        self._ruc_proveedor = ruc_proveedor or None

    def generate_factura(
        self,
        factura: Factura,
        empresa: Empresa,
        dir_establecimiento: str | None,
    ) -> str:
        root = ET.Element("factura", attrib={"id": "comprobante", "version": _VERSION_FACTURA})
        self._info_tributaria(root, factura, empresa)
        self._info_factura(root, factura, empresa, dir_establecimiento)
        self._detalles(root, factura)
        self._retenciones(root, factura)
        self._info_adicional(root, factura, empresa)
        return ET.tostring(root, encoding="UTF-8", xml_declaration=True).decode("utf-8")

    @staticmethod
    def _info_tributaria(root: ET.Element, factura: Factura, empresa: Empresa) -> None:
        it = ET.SubElement(root, "infoTributaria")
        _txt(it, "ambiente", factura.ambiente.valor)
        _txt(it, "tipoEmision", factura.tipo_emision.valor)
        _txt(it, "razonSocial", _v(empresa.razon_social))
        _txt(it, "nombreComercial", _v(empresa.nombre_comercial))
        _txt(it, "ruc", _v(empresa.ruc))
        _txt(it, "claveAcceso", factura.clave_acceso.valor)
        _txt(it, "codDoc", factura.cod_doc.valor.zfill(2))
        _txt(it, "estab", factura.estab.valor)
        _txt(it, "ptoEmi", factura.pto_emi.valor)
        _txt(it, "secuencial", factura.secuencial.valor)
        _txt(it, "dirMatriz", _v(empresa.direccion_matriz))
        _txt(it, "agenteRetencion", _v(empresa.agente_retencion))
        _txt(it, "contribuyenteRimpe", _v(empresa.contribuyente_rimpe))

    @staticmethod
    def _info_factura(
        root: ET.Element, factura: Factura, empresa: Empresa, dir_establecimiento: str | None
    ) -> None:
        inf = ET.SubElement(root, "infoFactura")
        _txt(inf, "fechaEmision", _fecha(factura.fecha_emision))
        _txt(inf, "dirEstablecimiento", dir_establecimiento)
        _txt(inf, "contribuyenteEspecial", _v(empresa.contribuyente_especial))
        _txt(inf, "obligadoContabilidad", _v(empresa.obligado_contabilidad))
        _txt(inf, "tipoIdentificacionComprador", factura.tipo_id_comprador.valor)
        _txt(inf, "guiaRemision", factura.guia_remision)
        _txt(inf, "razonSocialComprador", factura.razon_social_comprador)
        _txt(inf, "identificacionComprador", factura.id_comprador.valor)
        _txt(inf, "direccionComprador", factura.direccion_comprador)
        _txt(inf, "totalSinImpuestos", _dec(factura.total_sin_impuestos()))
        _txt(inf, "totalDescuento", _dec(factura.total_descuento()))

        _total_con_impuestos(inf, factura)

        _txt(inf, "propina", _dec(factura.propina.valor))
        _txt(inf, "importeTotal", _dec(factura.importe_total()))
        _txt(inf, "moneda", factura.moneda)

        EtreeXMLGenerator._pagos(inf, factura)

    @staticmethod
    def _pagos(inf: ET.Element, doc) -> None:
        if not doc.pagos:
            return
        pagos = ET.SubElement(inf, "pagos")
        for p in doc.pagos:
            pago = ET.SubElement(pagos, "pago")
            _txt(pago, "formaPago", p.forma_pago.valor)
            _txt(pago, "total", _dec(p.total.valor))
            _txt(pago, "plazo", _dec(p.plazo) if p.plazo is not None else None)
            _txt(pago, "unidadTiempo", p.unidad_tiempo)

    @staticmethod
    def _detalles(root: ET.Element, factura, tags_codigo: tuple[str, str] = ("codigoPrincipal", "codigoAuxiliar")) -> None:
        detalles = ET.SubElement(root, "detalles")
        for d in factura.detalles:
            det = ET.SubElement(detalles, "detalle")
            _txt(det, tags_codigo[0], d.codigo_principal)
            _txt(det, tags_codigo[1], d.codigo_auxiliar)
            _txt(det, "descripcion", d.descripcion)
            _txt(det, "cantidad", _dec(d.cantidad.valor, "0.000001"))
            _txt(det, "precioUnitario", _dec(d.precio_unitario.valor, "0.000001"))
            _txt(det, "descuento", _dec(d.descuento.valor))
            _txt(det, "precioTotalSinImpuesto", _dec(d.precio_total_sin_impuestos.valor))

            if d.detalles_adicionales:
                adicionales = ET.SubElement(det, "detallesAdicionales")
                for da in d.detalles_adicionales[:_MAX_DETALLES_ADICIONALES]:
                    ad = ET.SubElement(adicionales, "detAdicional")
                    ad.set("nombre", da.nombre[:_MAX_TEXTO])
                    ad.set("valor", da.valor[:_MAX_TEXTO])

            impuestos = ET.SubElement(det, "impuestos")
            for imp in d.impuestos:
                i = ET.SubElement(impuestos, "impuesto")
                _txt(i, "codigo", imp.codigo)
                _txt(i, "codigoPorcentaje", imp.codigo_porcentaje)
                _txt(i, "tarifa", _dec(imp.tarifa.valor))
                _txt(i, "baseImponible", _dec(imp.base_imponible.valor))
                _txt(i, "valor", _dec(imp.valor.valor))

    @staticmethod
    def _retenciones(root: ET.Element, factura: Factura) -> None:
        if not factura.retenciones:
            return
        retenciones = ET.SubElement(root, "retenciones")
        for r in factura.retenciones:
            el = ET.SubElement(retenciones, "retencion")
            _txt(el, "codigo", r.codigo)
            _txt(el, "codigoPorcentaje", r.codigo_porcentaje)
            _txt(el, "tarifa", _dec(r.tarifa.valor))
            _txt(el, "valor", _dec(r.valor.valor))

    def _info_adicional(
        self, root: ET.Element, factura, empresa: Empresa, correo: str | None = None, telefono: str | None = None
    ) -> None:
        """`correo`/`telefono` del receptor; por defecto los del comprador del documento."""
        info = ET.SubElement(root, "infoAdicional")
        if correo is None and getattr(factura, "correo_comprador", None) is not None:
            correo = factura.correo_comprador.valor
        telefono = telefono if telefono is not None else getattr(factura, "telefono_comprador", None)
        campos: list[tuple[str, str]] = [("Email", correo)] if correo else []
        if telefono:
            campos.append(("Telefono", telefono))
        if empresa.gran_contribuyente and empresa.contribuyente_especial:
            campos.append(("Contribuyente Especial", str(empresa.contribuyente_especial)))
        campos.extend((str(ia.nombre), str(ia.valor)) for ia in factura.info_adicional)
        maximo = _MAX_INFO_ADICIONAL  # el XSD admite hasta 15 campos
        if self._ruc_proveedor:
            # El del cliente se descarta: manda el configurado. Se reserva su lugar antes de recortar.
            campos = [(n, v) for n, v in campos if n.strip().lower() != _NOMBRE_RUC_PROVEEDOR.lower()]
            maximo -= 1
        campos = campos[:maximo]
        if empresa.regimen is not None:
            if len(campos) < maximo:
                campos.append((_NOMBRE_REGIMEN, str(empresa.regimen)))
            else:
                _log.warning(
                    "El documento se emite sin el Régimen de la empresa %s: los campos adicionales del "
                    "cliente ya ocupan los %d lugares disponibles.", _v(empresa.ruc), maximo,
                )
        if self._ruc_proveedor:
            campos.append((_NOMBRE_RUC_PROVEEDOR, self._ruc_proveedor))
        if not campos:
            root.remove(info)  # el XSD no admite un bloque infoAdicional sin campos
            return
        for nombre, valor in campos:
            ca = ET.SubElement(info, "campoAdicional")
            ca.set("nombre", nombre)
            ca.text = valor[:_MAX_TEXTO]

    def generate_nota_credito(self, nota, empresa: Empresa, dir_establecimiento: str | None) -> str:
        root = ET.Element("notaCredito", attrib={"id": "comprobante", "version": _VERSION_NOTA_CREDITO})
        self._info_tributaria(root, nota, empresa)

        inf = ET.SubElement(root, "infoNotaCredito")
        _txt(inf, "fechaEmision", _fecha(nota.fecha_emision))
        _txt(inf, "dirEstablecimiento", dir_establecimiento)
        _txt(inf, "tipoIdentificacionComprador", nota.tipo_id_comprador.valor)
        _txt(inf, "razonSocialComprador", nota.razon_social_comprador)
        _txt(inf, "identificacionComprador", nota.id_comprador.valor)
        _txt(inf, "contribuyenteEspecial", _v(empresa.contribuyente_especial))
        _txt(inf, "obligadoContabilidad", _v(empresa.obligado_contabilidad))
        _txt(inf, "codDocModificado", nota.cod_doc_modificado.valor)
        _txt(inf, "numDocModificado", _num_doc(nota.num_doc_modificado.valor, con_guiones=True))
        _txt(inf, "fechaEmisionDocSustento", _fecha(nota.fecha_emision_doc_sustento))
        _txt(inf, "totalSinImpuestos", _dec(nota.total_sin_impuestos()))
        _txt(inf, "valorModificacion", _dec(nota.valor_modificacion()))
        _txt(inf, "moneda", nota.moneda)
        _total_con_impuestos(inf, nota, con_tarifa=False)  # el XSD de la nota de credito no admite tarifa aqui
        _txt(inf, "motivo", nota.motivo)

        self._detalles(root, nota, tags_codigo=("codigoInterno", "codigoAdicional"))
        self._info_adicional(root, nota, empresa)
        return ET.tostring(root, encoding="UTF-8", xml_declaration=True).decode("utf-8")

    def generate_nota_debito(self, nota, empresa: Empresa, dir_establecimiento: str | None) -> str:
        root = ET.Element("notaDebito", attrib={"id": "comprobante", "version": _VERSION_NOTA_DEBITO})
        self._info_tributaria(root, nota, empresa)

        inf = ET.SubElement(root, "infoNotaDebito")
        _txt(inf, "fechaEmision", _fecha(nota.fecha_emision))
        _txt(inf, "dirEstablecimiento", dir_establecimiento)
        _txt(inf, "tipoIdentificacionComprador", nota.tipo_id_comprador.valor)
        _txt(inf, "razonSocialComprador", nota.razon_social_comprador)
        _txt(inf, "identificacionComprador", nota.id_comprador.valor)
        _txt(inf, "contribuyenteEspecial", _v(empresa.contribuyente_especial))
        _txt(inf, "obligadoContabilidad", _v(empresa.obligado_contabilidad))
        _txt(inf, "codDocModificado", nota.cod_doc_modificado.valor)
        _txt(inf, "numDocModificado", _num_doc(nota.num_doc_modificado.valor, con_guiones=True))
        _txt(inf, "fechaEmisionDocSustento", _fecha(nota.fecha_emision_doc_sustento))
        _txt(inf, "totalSinImpuestos", _dec(nota.total_sin_impuestos()))

        impuestos = ET.SubElement(inf, "impuestos")
        for imp in nota.impuestos:
            i = ET.SubElement(impuestos, "impuesto")
            _txt(i, "codigo", imp.codigo)
            _txt(i, "codigoPorcentaje", imp.codigo_porcentaje)
            _txt(i, "tarifa", _dec(imp.tarifa.valor))
            _txt(i, "baseImponible", _dec(imp.base_imponible.valor))
            _txt(i, "valor", _dec(imp.valor.valor))

        _txt(inf, "valorTotal", _dec(nota.valor_total()))
        self._pagos(inf, nota)

        motivos = ET.SubElement(root, "motivos")
        for m in nota.motivos:
            mot = ET.SubElement(motivos, "motivo")
            _txt(mot, "razon", m.razon)
            _txt(mot, "valor", _dec(m.valor.valor))

        self._info_adicional(root, nota, empresa)
        return ET.tostring(root, encoding="UTF-8", xml_declaration=True).decode("utf-8")

    def generate_liquidacion(self, liq, empresa: Empresa, dir_establecimiento: str | None) -> str:
        root = ET.Element("liquidacionCompra", attrib={"id": "comprobante", "version": _VERSION_LIQUIDACION})
        self._info_tributaria(root, liq, empresa)

        inf = ET.SubElement(root, "infoLiquidacionCompra")
        _txt(inf, "fechaEmision", _fecha(liq.fecha_emision))
        _txt(inf, "dirEstablecimiento", dir_establecimiento)
        _txt(inf, "contribuyenteEspecial", _v(empresa.contribuyente_especial))
        _txt(inf, "obligadoContabilidad", _v(empresa.obligado_contabilidad))
        _txt(inf, "tipoIdentificacionProveedor", liq.tipo_id_proveedor.valor)
        _txt(inf, "razonSocialProveedor", liq.razon_social_proveedor)
        _txt(inf, "identificacionProveedor", liq.id_proveedor.valor)
        _txt(inf, "direccionProveedor", liq.direccion_proveedor)
        _txt(inf, "totalSinImpuestos", _dec(liq.total_sin_impuestos()))
        _txt(inf, "totalDescuento", _dec(liq.total_descuento()))
        _txt(inf, "codDocReembolso", liq.cod_doc_reembolso)
        if liq.requiere_reembolsos() or liq.reembolsos:
            base, impuesto = liq.total_base_reembolso(), liq.total_impuesto_reembolso()
            _txt(inf, "totalComprobantesReembolso", _dec(base + impuesto))
            _txt(inf, "totalBaseImponibleReembolso", _dec(base))
            _txt(inf, "totalImpuestoReembolso", _dec(impuesto))
        _total_con_impuestos(inf, liq)
        _txt(inf, "importeTotal", _dec(liq.importe_total()))
        _txt(inf, "moneda", liq.moneda)
        self._pagos(inf, liq)

        self._detalles(root, liq)

        if liq.requiere_reembolsos() or liq.reembolsos:
            reembolsos = ET.SubElement(root, "reembolsos")
            for r in liq.reembolsos:
                el = ET.SubElement(reembolsos, "reembolsoDetalle")
                _txt(el, "tipoIdentificacionProveedorReembolso", r.tipo_id_proveedor)
                _txt(el, "identificacionProveedorReembolso", r.id_proveedor)
                _txt(el, "codPaisPagoProveedorReembolso", r.cod_pais_pago_proveedor)
                _txt(el, "tipoProveedorReembolso", r.tipo_proveedor)
                _txt(el, "codDocReembolso", r.cod_doc_reembolso)
                _txt(el, "estabDocReembolso", r.estab_doc_reembolso)
                _txt(el, "ptoEmiDocReembolso", r.pto_emi_reembolso)
                _txt(el, "secuencialDocReembolso", r.secuencial_reembolso)
                _txt(el, "fechaEmisionDocReembolso", _fecha(r.fecha_emision_reembolso))
                _txt(el, "numeroautorizacionDocReemb", r.num_autorizacion_reembolso)
                detalle = ET.SubElement(el, "detalleImpuestos")
                for imp in r.impuestos:
                    di = ET.SubElement(detalle, "detalleImpuesto")
                    _txt(di, "codigo", imp.codigo)
                    _txt(di, "codigoPorcentaje", imp.codigo_porcentaje)
                    _txt(di, "tarifa", _dec(imp.tarifa.valor))
                    _txt(di, "baseImponibleReembolso", _dec(imp.base_imponible.valor))
                    _txt(di, "impuestoReembolso", _dec(imp.impuesto.valor))

        if liq.maquina_fiscal_marca and liq.maquina_fiscal_modelo and liq.maquina_fiscal_serie:
            mf = ET.SubElement(root, "maquinaFiscal")
            _txt(mf, "marca", liq.maquina_fiscal_marca)
            _txt(mf, "modelo", liq.maquina_fiscal_modelo)
            _txt(mf, "serie", liq.maquina_fiscal_serie)

        self._info_adicional(
            root, liq, empresa, correo=liq.correo_proveedor.valor if liq.correo_proveedor else None, telefono=liq.telefono_proveedor
        )
        return ET.tostring(root, encoding="UTF-8", xml_declaration=True).decode("utf-8")

    def generate_retencion(self, ret, empresa: Empresa, dir_establecimiento: str | None) -> str:
        root = ET.Element("comprobanteRetencion", attrib={"id": "comprobante", "version": _VERSION_RETENCION})
        self._info_tributaria(root, ret, empresa)

        inf = ET.SubElement(root, "infoCompRetencion")
        _txt(inf, "fechaEmision", _fecha(ret.fecha_emision))
        _txt(inf, "dirEstablecimiento", dir_establecimiento)
        _txt(inf, "contribuyenteEspecial", _v(empresa.contribuyente_especial))
        _txt(inf, "obligadoContabilidad", _v(empresa.obligado_contabilidad))
        _txt(inf, "tipoIdentificacionSujetoRetenido", ret.tipo_id_sujeto_retenido.valor)
        _txt(inf, "tipoSujetoRetenido", ret.tipo_sujeto_retenido)
        _txt(inf, "parteRel", ret.tipo_rel)
        _txt(inf, "razonSocialSujetoRetenido", ret.razon_social_sujeto_retenido)
        _txt(inf, "identificacionSujetoRetenido", ret.id_sujeto_retenido.valor)
        _txt(inf, "periodoFiscal", ret.periodo_fiscal.valor)

        docs = ET.SubElement(root, "docsSustento")
        for doc in ret.docs_sustento:
            self._doc_sustento(docs, doc)

        self._info_adicional(
            root, ret, empresa, correo=ret.correo_sujeto_retenido.valor if ret.correo_sujeto_retenido else None, telefono=ret.telefono_sujeto_retenido
        )
        return ET.tostring(root, encoding="UTF-8", xml_declaration=True).decode("utf-8")

    @staticmethod
    def _doc_sustento(docs: ET.Element, doc) -> None:
        ds = ET.SubElement(docs, "docSustento")
        _txt(ds, "codSustento", doc.cod_sustento.valor)
        _txt(ds, "codDocSustento", doc.cod_doc_sustento.valor)
        _txt(ds, "numDocSustento", _num_doc(doc.num_doc_sustento.valor, con_guiones=False))
        _txt(ds, "fechaEmisionDocSustento", _fecha(doc.fecha_emision_doc_sustento))
        _txt(ds, "fechaRegistroContable", _fecha(doc.fecha_registro_fiscal))
        _txt(ds, "numAutDocSustento", doc.num_aut_doc_sustento.valor)
        _txt(ds, "pagoLocExt", doc.pago_ext_loc.valor)
        if doc.tipo_regi is not None and doc.tipo_regi.valor == "02":
            _txt(ds, "tipoRegi", doc.tipo_regi.valor)
            _txt(ds, "paisEfecPago", _v(doc.pago_efec_pago))
            _txt(ds, "aplicConvDobTrib", _v(doc.aplic_conv_dob_trib))
            if _v(doc.aplic_conv_dob_trib) == "NO":
                _txt(ds, "pagExtSujRetNorLeg", _v(doc.pag_ext_suj_ret_nor_leg))
            _txt(ds, "pagoRegFis", _v(doc.pago_reg_fis))

        if doc.requiere_reembolsos() or doc.reembolsos:
            base = sum((Decimal(str(i.base_imponible.valor)) for r in doc.reembolsos for i in r.impuestos), Decimal("0"))
            imp = sum((Decimal(str(i.impuesto.valor)) for r in doc.reembolsos for i in r.impuestos), Decimal("0"))
            _txt(ds, "totalComprobantesReembolso", _dec(base + imp))
            _txt(ds, "totalBaseImponibleReembolso", _dec(base))
            _txt(ds, "totalImpuestoReembolso", _dec(imp))
        _txt(ds, "totalSinImpuestos", _dec(doc.total_sin_impuestos()))
        _txt(ds, "importeTotal", _dec(doc.importe_total()))

        impuestos = ET.SubElement(ds, "impuestosDocSustento")
        for i in doc.impuestos:
            el = ET.SubElement(impuestos, "impuestoDocSustento")
            _txt(el, "codImpuestoDocSustento", i.codigo)
            _txt(el, "codigoPorcentaje", i.codigo_porcentaje)
            _txt(el, "baseImponible", _dec(i.base_imponible.valor))
            _txt(el, "tarifa", _dec(i.tarifa.valor))
            _txt(el, "valorImpuesto", _dec(i.valor.valor))

        retenciones = ET.SubElement(ds, "retenciones")
        for r in doc.retenciones:
            el = ET.SubElement(retenciones, "retencion")
            _txt(el, "codigo", r.codigo)
            _txt(el, "codigoRetencion", r.codigo_retencion.valor)
            _txt(el, "baseImponible", _dec(r.base_imponible.valor))
            _txt(el, "porcentajeRetener", _dec(r.porcentaje_retener.valor))
            _txt(el, "valorRetenido", _dec(r.valor_retenido.valor))
            if r.fecha_pago_div is not None:
                div = ET.SubElement(el, "dividendos")
                _txt(div, "fechaPagoDiv", _fecha(r.fecha_pago_div))
                _txt(div, "imRentaSoc", _dec(r.im_renta_soc.valor) if r.im_renta_soc is not None else None)
                _txt(div, "ejerFisUtDiv", r.ejer_fis_ut_div)
            if r.num_caj_ban is not None:
                banano = ET.SubElement(el, "compraCajBanano")
                _txt(banano, "numCajBan", r.num_caj_ban)
                _txt(banano, "precCajBan", _dec(r.prec_caj_ban.valor) if r.prec_caj_ban is not None else None)

        if doc.requiere_reembolsos() or doc.reembolsos:
            reembolsos = ET.SubElement(ds, "reembolsos")
            for r in doc.reembolsos:
                el = ET.SubElement(reembolsos, "reembolsoDetalle")
                _txt(el, "tipoIdentificacionProveedorReembolso", r.tipo_id_proveedor)
                _txt(el, "identificacionProveedorReembolso", r.id_proveedor)
                _txt(el, "codPaisPagoProveedorReembolso", r.cod_pais_pago_proveedor)
                _txt(el, "tipoProveedorReembolso", r.tipo_proveedor)
                _txt(el, "codDocReembolso", r.cod_doc_reembolso)
                _txt(el, "estabDocReembolso", r.estab_doc_reembolso)
                _txt(el, "ptoEmiDocReembolso", r.pto_emi_reembolso)
                _txt(el, "secuencialDocReembolso", r.secuencial_reembolso)
                _txt(el, "fechaEmisionDocReembolso", _fecha(r.fecha_emision_reembolso))
                _txt(el, "numeroAutorizacionDocReemb", r.num_autorizacion_reembolso)
                detalle = ET.SubElement(el, "detalleImpuestos")
                for i in r.impuestos:
                    di = ET.SubElement(detalle, "detalleImpuesto")
                    _txt(di, "codigo", i.codigo)
                    _txt(di, "codigoPorcentaje", i.codigo_porcentaje)
                    _txt(di, "tarifa", _tarifa_entera(i.tarifa.valor))  # en retenciones el XSD pide entero
                    _txt(di, "baseImponibleReembolso", _dec(i.base_imponible.valor))
                    _txt(di, "impuestoReembolso", _dec(i.impuesto.valor))

        pagos = ET.SubElement(ds, "pagos")
        for p in doc.pagos:
            pago = ET.SubElement(pagos, "pago")
            _txt(pago, "formaPago", p.forma_pago.valor)
            _txt(pago, "total", _dec(p.total.valor))

    def generate_guia_remision(self, guia, empresa: Empresa, dir_establecimiento: str | None) -> str:
        root = ET.Element("guiaRemision", attrib={"id": "comprobante", "version": _VERSION_GUIA})
        self._info_tributaria(root, guia, empresa)

        inf = ET.SubElement(root, "infoGuiaRemision")
        _txt(inf, "dirEstablecimiento", dir_establecimiento)
        _txt(inf, "dirPartida", guia.dir_partida)
        _txt(inf, "razonSocialTransportista", guia.razon_social_transportista)
        _txt(inf, "tipoIdentificacionTransportista", guia.tipo_id_transportista.valor)
        _txt(inf, "rucTransportista", guia.ruc_transportista.valor)
        _txt(inf, "obligadoContabilidad", _v(empresa.obligado_contabilidad))
        _txt(inf, "contribuyenteEspecial", _v(empresa.contribuyente_especial))
        _txt(inf, "fechaIniTransporte", _fecha(guia.fecha_ini_transporte))
        _txt(inf, "fechaFinTransporte", _fecha(guia.fecha_fin_transporte))
        _txt(inf, "placa", guia.placa.valor)

        destinatarios = ET.SubElement(root, "destinatarios")
        for d in guia.destinatarios:
            el = ET.SubElement(destinatarios, "destinatario")
            _txt(el, "identificacionDestinatario", d.id_destinatario.valor)
            _txt(el, "razonSocialDestinatario", d.razon_social_destinatario)
            _txt(el, "dirDestinatario", d.dir_destinatario)
            _txt(el, "motivoTraslado", d.motivo_traslado)
            _txt(el, "docAduaneroUnico", d.doc_aduanero_unico)
            _txt(el, "codEstabDestino", d.cod_estab_destino)
            _txt(el, "ruta", d.ruta)
            _txt(el, "codDocSustento", _v(d.cod_doc_sustento))
            _txt(el, "numDocSustento", _num_doc(d.num_doc_sustento.valor, con_guiones=True) if d.num_doc_sustento else None)
            _txt(el, "numAutDocSustento", _v(d.num_aut_doc_sustento))
            _txt(el, "fechaEmisionDocSustento", _fecha(d.fecha_emision_doc_sustento))
            detalles = ET.SubElement(el, "detalles")
            for det in d.detalles:
                de = ET.SubElement(detalles, "detalle")
                _txt(de, "codigoInterno", det.codigo_interno)
                _txt(de, "codigoAdicional", det.codigo_adicional)
                _txt(de, "descripcion", det.descripcion)
                _txt(de, "cantidad", _dec(det.cantidad.valor, "0.000001"))
                if det.detalles_adicionales:
                    adicionales = ET.SubElement(de, "detallesAdicionales")
                    for da in det.detalles_adicionales[:_MAX_DETALLES_ADICIONALES]:
                        ad = ET.SubElement(adicionales, "detAdicional")
                        ad.set("nombre", da.nombre[:_MAX_TEXTO])
                        ad.set("valor", da.valor[:_MAX_TEXTO])

        self._info_adicional(
            root, guia, empresa, correo=guia.correo_transportista.valor if guia.correo_transportista else None, telefono=guia.telefono_transportista
        )
        return ET.tostring(root, encoding="UTF-8", xml_declaration=True).decode("utf-8")
