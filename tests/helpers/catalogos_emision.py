"""Catalogos del SRI que usan los productos del portal de emision, para sembrar el repositorio en memoria."""
from __future__ import annotations

from src.domain.catalogos.entities.catalogos import CatTarifaIce, CatTarifaIva
from src.domain.catalogos.value_objects.catalogo import CodigoEnteroCatalogo, PorcentajeCatalogo, TextoCatalogo

# codigo_porcentaje -> porcentaje del IVA
TARIFAS_IVA = {4: 15.0, 5: 5.0}
# codigo_porcentaje -> (tarifa_advalorem, tarifa_especifica)
TARIFAS_ICE = {3023: (10.0, None), 3024: (None, 1.5)}


def sembrar_tarifas(catalogos) -> None:
    """IVA 15 % (codigo 4) y 5 % (codigo 5); ICE 3023 (advalorem 10) y 3024 (solo especifica 1,5).

    Los codigos del catalogo deben ser > 0 (`CodigoEnteroCatalogo`), por eso no hay un IVA 0 % con codigo 0.
    """
    for codigo, porcentaje in TARIFAS_IVA.items():
        if catalogos.obtener("cat_tarifa_iva", codigo) is None:
            catalogos.crear("cat_tarifa_iva", CatTarifaIva(
                codigo=CodigoEnteroCatalogo(codigo), porcentaje=PorcentajeCatalogo(porcentaje),
                descripcion=TextoCatalogo(f"IVA {porcentaje:g}%"),
            ))
    for codigo, (advalorem, especifica) in TARIFAS_ICE.items():
        if catalogos.obtener("cat_tarifa_ice", codigo) is None:
            catalogos.crear("cat_tarifa_ice", CatTarifaIce(
                codigo=CodigoEnteroCatalogo(codigo), descripcion=TextoCatalogo(f"ICE {codigo}"),
                tarifa_advalorem=advalorem, tarifa_especifica=especifica,
            ))


# renta: codigo -> (porcentaje_desde, porcentaje_hasta); iva: codigo -> porcentaje; isd: codigo -> porcentaje
RETENCIONES_RENTA = {"312": (1.75, 1.75), "303": (10.0, 10.0), "3440": (0.0, 5.0)}
RETENCIONES_IVA = {9: 30.0, 10: 70.0, 11: 100.0}
RETENCIONES_ISD = {1: 5.0}
CODIGOS_SUSTENTO = ("01", "02", "03")
DOCUMENTOS_SUSTENTO = (1, 3)


def sembrar_retenciones(catalogos) -> None:
    """Retenciones de renta (312 = 1,75 %, 303 = 10 %, 3440 = entre 0 y 5 %), de IVA (9 = 30 %, 10 = 70 %, 11 = 100 %),
    de ISD (1 = 5 %), codigos de sustento 01 a 03 y los documentos sustento factura (1) y liquidacion (3)."""
    from src.domain.catalogos.entities.catalogos import (
        CatCodigoSustento, CatDocumentoSustento, CatRetencionIsd, CatRetencionIva, CatRetencionRenta,
    )
    from src.domain.catalogos.value_objects.catalogo import CodigoTextoCatalogo

    for codigo, (desde, hasta) in RETENCIONES_RENTA.items():
        catalogos.crear("cat_retencion_renta", CatRetencionRenta(
            id=None, descripcion=TextoCatalogo(f"Renta {codigo}"), porcentaje_desde=PorcentajeCatalogo(desde),
            porcentaje_hasta=PorcentajeCatalogo(hasta), codigo=CodigoTextoCatalogo(codigo)))
    for codigo, porcentaje in RETENCIONES_IVA.items():
        catalogos.crear("cat_retencion_iva", CatRetencionIva(
            codigo=CodigoEnteroCatalogo(codigo), porcentaje=PorcentajeCatalogo(porcentaje),
            descripcion=TextoCatalogo(f"IVA {porcentaje:g}%")))
    for codigo, porcentaje in RETENCIONES_ISD.items():
        catalogos.crear("cat_retencion_isd", CatRetencionIsd(
            codigo=CodigoEnteroCatalogo(codigo), porcentaje=PorcentajeCatalogo(porcentaje),
            descripcion=TextoCatalogo("ISD")))
    for codigo in CODIGOS_SUSTENTO:
        catalogos.crear("cat_codigo_sustento", CatCodigoSustento(
            codigo=CodigoTextoCatalogo(codigo), tipo=TextoCatalogo(f"Sustento {codigo}"), cod_tipo_comprobante=["01"]))
    for codigo in DOCUMENTOS_SUSTENTO:
        catalogos.crear("cat_documentos_sustento", CatDocumentoSustento(
            codigo=CodigoEnteroCatalogo(codigo), tipo=TextoCatalogo(f"Documento {codigo}")))
