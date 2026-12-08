from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.application.catalogos.dtos.list_catalogos_dto import (
    ListCatAmbienteInput,
    ListCatAmbienteOutput,
    ListCatCodigoSustentoInput,
    ListCatCodigoSustentoOutput,
    ListCatDocumentoSustentoInput,
    ListCatDocumentoSustentoOutput,
    ListCatFormaPagoInput,
    ListCatFormaPagoOutput,
    ListCatImpuestoInput,
    ListCatImpuestoOutput,
    ListCatImpuestoRetencionInput,
    ListCatImpuestoRetencionOutput,
    ListCatRetencionIsdInput,
    ListCatRetencionIsdOutput,
    ListCatRetencionIvaInput,
    ListCatRetencionIvaOutput,
    ListCatRetencionIvaPreRentaInput,
    ListCatRetencionIvaPreRentaOutput,
    ListCatRetencionRentaInput,
    ListCatRetencionRentaOutput,
    ListCatTarifaIceInput,
    ListCatTarifaIceOutput,
    ListCatTarifaIvaInput,
    ListCatTarifaIvaOutput,
    ListCatTipoComprobanteInput,
    ListCatTipoComprobanteOutput,
    ListCatTipoEmisionInput,
    ListCatTipoEmisionOutput,
    ListCatTipoIdentificacionInput,
    ListCatTipoIdentificacionOutput,
)
from src.application.catalogos.ports.catalogos_repository import CatalogosRepository
from src.domain.errors.domain_errors import DomainValidationError
from src.shared.result import Result

ListCatalogoInput = (
    ListCatAmbienteInput
    | ListCatCodigoSustentoInput
    | ListCatDocumentoSustentoInput
    | ListCatFormaPagoInput
    | ListCatImpuestoInput
    | ListCatImpuestoRetencionInput
    | ListCatRetencionIsdInput
    | ListCatRetencionIvaInput
    | ListCatRetencionIvaPreRentaInput
    | ListCatRetencionRentaInput
    | ListCatTarifaIceInput
    | ListCatTarifaIvaInput
    | ListCatTipoComprobanteInput
    | ListCatTipoEmisionInput
    | ListCatTipoIdentificacionInput
)

ListCatalogoOutput = (
    ListCatAmbienteOutput
    | ListCatCodigoSustentoOutput
    | ListCatDocumentoSustentoOutput
    | ListCatFormaPagoOutput
    | ListCatImpuestoOutput
    | ListCatImpuestoRetencionOutput
    | ListCatRetencionIsdOutput
    | ListCatRetencionIvaOutput
    | ListCatRetencionIvaPreRentaOutput
    | ListCatRetencionRentaOutput
    | ListCatTarifaIceOutput
    | ListCatTarifaIvaOutput
    | ListCatTipoComprobanteOutput
    | ListCatTipoEmisionOutput
    | ListCatTipoIdentificacionOutput
)

_LIST_MAPPING: dict[type[Any], tuple[str, type[Any]]] = {
    ListCatAmbienteInput: ("cat_ambientes", ListCatAmbienteOutput),
    ListCatCodigoSustentoInput: ("cat_codigo_sustento", ListCatCodigoSustentoOutput),
    ListCatDocumentoSustentoInput: ("cat_documentos_sustento", ListCatDocumentoSustentoOutput),
    ListCatFormaPagoInput: ("cat_formas_pago", ListCatFormaPagoOutput),
    ListCatImpuestoInput: ("cat_impuestos", ListCatImpuestoOutput),
    ListCatImpuestoRetencionInput: ("cat_impuestos_retencion", ListCatImpuestoRetencionOutput),
    ListCatRetencionIsdInput: ("cat_retencion_isd", ListCatRetencionIsdOutput),
    ListCatRetencionIvaInput: ("cat_retencion_iva", ListCatRetencionIvaOutput),
    ListCatRetencionIvaPreRentaInput: (
        "cat_retencion_ivapre_renta",
        ListCatRetencionIvaPreRentaOutput,
    ),
    ListCatRetencionRentaInput: ("cat_retencion_renta", ListCatRetencionRentaOutput),
    ListCatTarifaIceInput: ("cat_tarifa_ice", ListCatTarifaIceOutput),
    ListCatTarifaIvaInput: ("cat_tarifa_iva", ListCatTarifaIvaOutput),
    ListCatTipoComprobanteInput: ("cat_tipo_comprobantes", ListCatTipoComprobanteOutput),
    ListCatTipoEmisionInput: ("cat_tipo_emision", ListCatTipoEmisionOutput),
    ListCatTipoIdentificacionInput: ("cat_tipo_identificacion", ListCatTipoIdentificacionOutput),
}


@dataclass
class ListCatalogosUseCase:
    repository: CatalogosRepository

    def execute(self, dto: ListCatalogoInput) -> Result[ListCatalogoOutput]:
        try:
            mapping = _LIST_MAPPING.get(type(dto))
            if mapping is None:
                raise DomainValidationError(
                    f"Tipo de DTO no soportado para list: {type(dto).__name__}."
                )

            catalogo, output_cls = mapping
            filters = dto.to_filters()
            page = int(filters.pop("page", 1))
            limit = int(filters.pop("limit", 20))

            data = self.repository.listar(
                catalogo=catalogo,
                filtros=filters,
                page=page,
                limit=limit,
            )

            output = output_cls.from_domain(
                items=data.items,
                total=data.total,
                limit=data.limit,
                page=data.page,
                total_pages=data.total_pages,
            )
            return Result.ok(output)
        except Exception as exc:
            return Result.from_exception(exc)
