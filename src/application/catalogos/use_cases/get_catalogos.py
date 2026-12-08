from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.application.catalogos.dtos.get_catalogos_dto import (
    GetCatAmbienteInput,
    GetCatAmbienteOutput,
    GetCatCodigoSustentoInput,
    GetCatCodigoSustentoOutput,
    GetCatDocumentoSustentoInput,
    GetCatDocumentoSustentoOutput,
    GetCatFormaPagoInput,
    GetCatFormaPagoOutput,
    GetCatImpuestoInput,
    GetCatImpuestoOutput,
    GetCatImpuestoRetencionInput,
    GetCatImpuestoRetencionOutput,
    GetCatRetencionIsdInput,
    GetCatRetencionIsdOutput,
    GetCatRetencionIvaInput,
    GetCatRetencionIvaOutput,
    GetCatRetencionIvaPreRentaInput,
    GetCatRetencionIvaPreRentaOutput,
    GetCatRetencionRentaInput,
    GetCatRetencionRentaOutput,
    GetCatTarifaIceInput,
    GetCatTarifaIceOutput,
    GetCatTarifaIvaInput,
    GetCatTarifaIvaOutput,
    GetCatTipoComprobanteInput,
    GetCatTipoComprobanteOutput,
    GetCatTipoEmisionInput,
    GetCatTipoEmisionOutput,
    GetCatTipoIdentificacionInput,
    GetCatTipoIdentificacionOutput,
)
from src.application.catalogos.ports.catalogos_repository import CatalogosRepository
from src.domain.errors.domain_errors import DomainValidationError, EntityNotFoundError
from src.shared.result import Result

GetCatalogoInput = (
    GetCatAmbienteInput
    | GetCatCodigoSustentoInput
    | GetCatDocumentoSustentoInput
    | GetCatFormaPagoInput
    | GetCatImpuestoInput
    | GetCatImpuestoRetencionInput
    | GetCatRetencionIsdInput
    | GetCatRetencionIvaInput
    | GetCatRetencionIvaPreRentaInput
    | GetCatRetencionRentaInput
    | GetCatTarifaIceInput
    | GetCatTarifaIvaInput
    | GetCatTipoComprobanteInput
    | GetCatTipoEmisionInput
    | GetCatTipoIdentificacionInput
)

GetCatalogoOutput = (
    GetCatAmbienteOutput
    | GetCatCodigoSustentoOutput
    | GetCatDocumentoSustentoOutput
    | GetCatFormaPagoOutput
    | GetCatImpuestoOutput
    | GetCatImpuestoRetencionOutput
    | GetCatRetencionIsdOutput
    | GetCatRetencionIvaOutput
    | GetCatRetencionIvaPreRentaOutput
    | GetCatRetencionRentaOutput
    | GetCatTarifaIceOutput
    | GetCatTarifaIvaOutput
    | GetCatTipoComprobanteOutput
    | GetCatTipoEmisionOutput
    | GetCatTipoIdentificacionOutput
)

_GET_MAPPING: dict[type[Any], tuple[str, type[Any]]] = {
    GetCatAmbienteInput: ("cat_ambientes", GetCatAmbienteOutput),
    GetCatCodigoSustentoInput: ("cat_codigo_sustento", GetCatCodigoSustentoOutput),
    GetCatDocumentoSustentoInput: ("cat_documentos_sustento", GetCatDocumentoSustentoOutput),
    GetCatFormaPagoInput: ("cat_formas_pago", GetCatFormaPagoOutput),
    GetCatImpuestoInput: ("cat_impuestos", GetCatImpuestoOutput),
    GetCatImpuestoRetencionInput: ("cat_impuestos_retencion", GetCatImpuestoRetencionOutput),
    GetCatRetencionIsdInput: ("cat_retencion_isd", GetCatRetencionIsdOutput),
    GetCatRetencionIvaInput: ("cat_retencion_iva", GetCatRetencionIvaOutput),
    GetCatRetencionIvaPreRentaInput: (
        "cat_retencion_ivapre_renta",
        GetCatRetencionIvaPreRentaOutput,
    ),
    GetCatRetencionRentaInput: ("cat_retencion_renta", GetCatRetencionRentaOutput),
    GetCatTarifaIceInput: ("cat_tarifa_ice", GetCatTarifaIceOutput),
    GetCatTarifaIvaInput: ("cat_tarifa_iva", GetCatTarifaIvaOutput),
    GetCatTipoComprobanteInput: ("cat_tipo_comprobantes", GetCatTipoComprobanteOutput),
    GetCatTipoEmisionInput: ("cat_tipo_emision", GetCatTipoEmisionOutput),
    GetCatTipoIdentificacionInput: ("cat_tipo_identificacion", GetCatTipoIdentificacionOutput),
}


def _extract_key(dto: Any) -> int | str:
    if hasattr(dto, "to_domain_key"):
        domain_key = dto.to_domain_key()
        return domain_key.valor
    if hasattr(dto, "id"):
        return dto.id
    raise DomainValidationError(f"No se pudo extraer la clave para {type(dto).__name__}.")


@dataclass
class GetCatalogosUseCase:
    repository: CatalogosRepository

    def execute(self, dto: GetCatalogoInput) -> Result[GetCatalogoOutput]:
        try:
            mapping = _GET_MAPPING.get(type(dto))
            if mapping is None:
                raise DomainValidationError(
                    f"Tipo de DTO no soportado para get: {type(dto).__name__}."
                )

            catalogo, output_cls = mapping
            key = _extract_key(dto)
            entity = self.repository.obtener(catalogo=catalogo, clave=key)
            if entity is None:
                raise EntityNotFoundError(entity="Catalogo", identifier={"catalogo": catalogo, "clave": key})

            return Result.ok(output_cls.from_domain(entity))
        except Exception as exc:
            return Result.from_exception(exc)
