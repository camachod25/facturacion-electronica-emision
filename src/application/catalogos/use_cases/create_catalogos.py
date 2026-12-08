from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.application.catalogos.dtos.create_catalogos_dto import (
    CreateCatAmbienteInput,
    CreateCatAmbienteOutput,
    CreateCatCodigoSustentoInput,
    CreateCatCodigoSustentoOutput,
    CreateCatDocumentoSustentoInput,
    CreateCatDocumentoSustentoOutput,
    CreateCatFormaPagoInput,
    CreateCatFormaPagoOutput,
    CreateCatImpuestoInput,
    CreateCatImpuestoOutput,
    CreateCatImpuestoRetencionInput,
    CreateCatImpuestoRetencionOutput,
    CreateCatRetencionIsdInput,
    CreateCatRetencionIsdOutput,
    CreateCatRetencionIvaInput,
    CreateCatRetencionIvaOutput,
    CreateCatRetencionIvaPreRentaInput,
    CreateCatRetencionIvaPreRentaOutput,
    CreateCatRetencionRentaInput,
    CreateCatRetencionRentaOutput,
    CreateCatTarifaIceInput,
    CreateCatTarifaIceOutput,
    CreateCatTarifaIvaInput,
    CreateCatTarifaIvaOutput,
    CreateCatTipoComprobanteInput,
    CreateCatTipoComprobanteOutput,
    CreateCatTipoEmisionInput,
    CreateCatTipoEmisionOutput,
    CreateCatTipoIdentificacionInput,
    CreateCatTipoIdentificacionOutput,
)
from src.application.catalogos.ports.catalogos_repository import CatalogosRepository
from src.domain.errors.domain_errors import DomainValidationError
from src.shared.result import Result

CreateCatalogoInput = (
    CreateCatAmbienteInput
    | CreateCatCodigoSustentoInput
    | CreateCatDocumentoSustentoInput
    | CreateCatFormaPagoInput
    | CreateCatImpuestoInput
    | CreateCatImpuestoRetencionInput
    | CreateCatRetencionIsdInput
    | CreateCatRetencionIvaInput
    | CreateCatRetencionIvaPreRentaInput
    | CreateCatRetencionRentaInput
    | CreateCatTarifaIceInput
    | CreateCatTarifaIvaInput
    | CreateCatTipoComprobanteInput
    | CreateCatTipoEmisionInput
    | CreateCatTipoIdentificacionInput
)

CreateCatalogoOutput = (
    CreateCatAmbienteOutput
    | CreateCatCodigoSustentoOutput
    | CreateCatDocumentoSustentoOutput
    | CreateCatFormaPagoOutput
    | CreateCatImpuestoOutput
    | CreateCatImpuestoRetencionOutput
    | CreateCatRetencionIsdOutput
    | CreateCatRetencionIvaOutput
    | CreateCatRetencionIvaPreRentaOutput
    | CreateCatRetencionRentaOutput
    | CreateCatTarifaIceOutput
    | CreateCatTarifaIvaOutput
    | CreateCatTipoComprobanteOutput
    | CreateCatTipoEmisionOutput
    | CreateCatTipoIdentificacionOutput
)

_CREATE_MAPPING: dict[type[Any], tuple[str, type[Any]]] = {
    CreateCatAmbienteInput: ("cat_ambientes", CreateCatAmbienteOutput),
    CreateCatCodigoSustentoInput: ("cat_codigo_sustento", CreateCatCodigoSustentoOutput),
    CreateCatDocumentoSustentoInput: (
        "cat_documentos_sustento",
        CreateCatDocumentoSustentoOutput,
    ),
    CreateCatFormaPagoInput: ("cat_formas_pago", CreateCatFormaPagoOutput),
    CreateCatImpuestoInput: ("cat_impuestos", CreateCatImpuestoOutput),
    CreateCatImpuestoRetencionInput: (
        "cat_impuestos_retencion",
        CreateCatImpuestoRetencionOutput,
    ),
    CreateCatRetencionIsdInput: ("cat_retencion_isd", CreateCatRetencionIsdOutput),
    CreateCatRetencionIvaInput: ("cat_retencion_iva", CreateCatRetencionIvaOutput),
    CreateCatRetencionIvaPreRentaInput: (
        "cat_retencion_ivapre_renta",
        CreateCatRetencionIvaPreRentaOutput,
    ),
    CreateCatRetencionRentaInput: ("cat_retencion_renta", CreateCatRetencionRentaOutput),
    CreateCatTarifaIceInput: ("cat_tarifa_ice", CreateCatTarifaIceOutput),
    CreateCatTarifaIvaInput: ("cat_tarifa_iva", CreateCatTarifaIvaOutput),
    CreateCatTipoComprobanteInput: (
        "cat_tipo_comprobantes",
        CreateCatTipoComprobanteOutput,
    ),
    CreateCatTipoEmisionInput: ("cat_tipo_emision", CreateCatTipoEmisionOutput),
    CreateCatTipoIdentificacionInput: (
        "cat_tipo_identificacion",
        CreateCatTipoIdentificacionOutput,
    ),
}


@dataclass
class CreateCatalogosUseCase:
    repository: CatalogosRepository

    def execute(self, dto: CreateCatalogoInput) -> Result[CreateCatalogoOutput]:
        try:
            mapping = _CREATE_MAPPING.get(type(dto))
            if mapping is None:
                raise DomainValidationError(
                    f"Tipo de DTO no soportado para create: {type(dto).__name__}."
                )

            catalogo, output_cls = mapping
            entidad = dto.to_domain()
            created = self.repository.crear(catalogo=catalogo, entidad=entidad)
            output = output_cls.from_domain(created)
            return Result.ok(output)
        except Exception as exc:
            return Result.from_exception(exc)
