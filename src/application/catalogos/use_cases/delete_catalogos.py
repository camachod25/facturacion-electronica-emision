from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.application.catalogos.dtos.delete_catalogos_dto import (
    DeleteCatAmbienteInput,
    DeleteCatAmbienteOutput,
    DeleteCatCodigoSustentoInput,
    DeleteCatCodigoSustentoOutput,
    DeleteCatDocumentoSustentoInput,
    DeleteCatDocumentoSustentoOutput,
    DeleteCatFormaPagoInput,
    DeleteCatFormaPagoOutput,
    DeleteCatImpuestoInput,
    DeleteCatImpuestoOutput,
    DeleteCatImpuestoRetencionInput,
    DeleteCatImpuestoRetencionOutput,
    DeleteCatRetencionIsdInput,
    DeleteCatRetencionIsdOutput,
    DeleteCatRetencionIvaInput,
    DeleteCatRetencionIvaOutput,
    DeleteCatRetencionIvaPreRentaInput,
    DeleteCatRetencionIvaPreRentaOutput,
    DeleteCatRetencionRentaInput,
    DeleteCatRetencionRentaOutput,
    DeleteCatTarifaIceInput,
    DeleteCatTarifaIceOutput,
    DeleteCatTarifaIvaInput,
    DeleteCatTarifaIvaOutput,
    DeleteCatTipoComprobanteInput,
    DeleteCatTipoComprobanteOutput,
    DeleteCatTipoEmisionInput,
    DeleteCatTipoEmisionOutput,
    DeleteCatTipoIdentificacionInput,
    DeleteCatTipoIdentificacionOutput,
)
from src.application.catalogos.ports.catalogos_repository import CatalogosRepository
from src.domain.errors.domain_errors import DomainValidationError, EntityNotFoundError
from src.shared.result import Result

DeleteCatalogoInput = (
    DeleteCatAmbienteInput
    | DeleteCatCodigoSustentoInput
    | DeleteCatDocumentoSustentoInput
    | DeleteCatFormaPagoInput
    | DeleteCatImpuestoInput
    | DeleteCatImpuestoRetencionInput
    | DeleteCatRetencionIsdInput
    | DeleteCatRetencionIvaInput
    | DeleteCatRetencionIvaPreRentaInput
    | DeleteCatRetencionRentaInput
    | DeleteCatTarifaIceInput
    | DeleteCatTarifaIvaInput
    | DeleteCatTipoComprobanteInput
    | DeleteCatTipoEmisionInput
    | DeleteCatTipoIdentificacionInput
)

DeleteCatalogoOutput = (
    DeleteCatAmbienteOutput
    | DeleteCatCodigoSustentoOutput
    | DeleteCatDocumentoSustentoOutput
    | DeleteCatFormaPagoOutput
    | DeleteCatImpuestoOutput
    | DeleteCatImpuestoRetencionOutput
    | DeleteCatRetencionIsdOutput
    | DeleteCatRetencionIvaOutput
    | DeleteCatRetencionIvaPreRentaOutput
    | DeleteCatRetencionRentaOutput
    | DeleteCatTarifaIceOutput
    | DeleteCatTarifaIvaOutput
    | DeleteCatTipoComprobanteOutput
    | DeleteCatTipoEmisionOutput
    | DeleteCatTipoIdentificacionOutput
)

_DELETE_MAPPING: dict[type[Any], tuple[str, type[Any]]] = {
    DeleteCatAmbienteInput: ("cat_ambientes", DeleteCatAmbienteOutput),
    DeleteCatCodigoSustentoInput: ("cat_codigo_sustento", DeleteCatCodigoSustentoOutput),
    DeleteCatDocumentoSustentoInput: (
        "cat_documentos_sustento",
        DeleteCatDocumentoSustentoOutput,
    ),
    DeleteCatFormaPagoInput: ("cat_formas_pago", DeleteCatFormaPagoOutput),
    DeleteCatImpuestoInput: ("cat_impuestos", DeleteCatImpuestoOutput),
    DeleteCatImpuestoRetencionInput: (
        "cat_impuestos_retencion",
        DeleteCatImpuestoRetencionOutput,
    ),
    DeleteCatRetencionIsdInput: ("cat_retencion_isd", DeleteCatRetencionIsdOutput),
    DeleteCatRetencionIvaInput: ("cat_retencion_iva", DeleteCatRetencionIvaOutput),
    DeleteCatRetencionIvaPreRentaInput: (
        "cat_retencion_ivapre_renta",
        DeleteCatRetencionIvaPreRentaOutput,
    ),
    DeleteCatRetencionRentaInput: ("cat_retencion_renta", DeleteCatRetencionRentaOutput),
    DeleteCatTarifaIceInput: ("cat_tarifa_ice", DeleteCatTarifaIceOutput),
    DeleteCatTarifaIvaInput: ("cat_tarifa_iva", DeleteCatTarifaIvaOutput),
    DeleteCatTipoComprobanteInput: ("cat_tipo_comprobantes", DeleteCatTipoComprobanteOutput),
    DeleteCatTipoEmisionInput: ("cat_tipo_emision", DeleteCatTipoEmisionOutput),
    DeleteCatTipoIdentificacionInput: (
        "cat_tipo_identificacion",
        DeleteCatTipoIdentificacionOutput,
    ),
}


def _extract_key(dto: Any) -> int | str:
    if hasattr(dto, "to_domain_key"):
        domain_key = dto.to_domain_key()
        return domain_key.valor
    if hasattr(dto, "id"):
        return dto.id
    raise DomainValidationError(f"No se pudo extraer la clave para {type(dto).__name__}.")


@dataclass
class DeleteCatalogosUseCase:
    repository: CatalogosRepository

    def execute(self, dto: DeleteCatalogoInput) -> Result[DeleteCatalogoOutput]:
        try:
            mapping = _DELETE_MAPPING.get(type(dto))
            if mapping is None:
                raise DomainValidationError(
                    f"Tipo de DTO no soportado para delete: {type(dto).__name__}."
                )

            catalogo, output_cls = mapping
            key = _extract_key(dto)
            deleted = self.repository.eliminar(catalogo=catalogo, clave=key)
            if not deleted:
                raise EntityNotFoundError(entity="Catalogo", identifier={"catalogo": catalogo, "clave": key})

            return Result.ok(output_cls.success(key))
        except Exception as exc:
            return Result.from_exception(exc)
