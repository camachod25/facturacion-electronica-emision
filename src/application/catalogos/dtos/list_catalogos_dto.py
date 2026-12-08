from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.application.catalogos.dtos.get_catalogos_dto import (
    GetCatAmbienteOutput,
    GetCatCodigoSustentoOutput,
    GetCatDocumentoSustentoOutput,
    GetCatFormaPagoOutput,
    GetCatImpuestoOutput,
    GetCatImpuestoRetencionOutput,
    GetCatRetencionIsdOutput,
    GetCatRetencionIvaOutput,
    GetCatRetencionIvaPreRentaOutput,
    GetCatRetencionRentaOutput,
    GetCatTarifaIceOutput,
    GetCatTarifaIvaOutput,
    GetCatTipoComprobanteOutput,
    GetCatTipoEmisionOutput,
    GetCatTipoIdentificacionOutput,
)
from src.domain.catalogos.entities.catalogos import (
    CatAmbiente,
    CatCodigoSustento,
    CatDocumentoSustento,
    CatFormaPago,
    CatImpuesto,
    CatImpuestoRetencion,
    CatRetencionIsd,
    CatRetencionIva,
    CatRetencionIvaPreRenta,
    CatRetencionRenta,
    CatTarifaIce,
    CatTarifaIva,
    CatTipoComprobante,
    CatTipoEmision,
    CatTipoIdentificacion,
)
from src.domain.errors.domain_errors import DomainValidationError


def _validate_page_limit(page: int, limit: int) -> None:
    if not isinstance(page, int) or page <= 0:
        raise DomainValidationError("page debe ser un entero mayor a cero.")
    if not isinstance(limit, int) or limit <= 0:
        raise DomainValidationError("limit debe ser un entero mayor a cero.")


def _optional_filters(payload: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in payload.items() if v is not None}


@dataclass(frozen=True)
class ListCatAmbienteInput:
    page: int = 1
    limit: int = 20
    codigo: int | None = None
    nombre: str | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatAmbienteOutput:
    items: list[GetCatAmbienteOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls, items: list[CatAmbiente], total: int, limit: int, page: int, total_pages: int
    ) -> "ListCatAmbienteOutput":
        return cls(
            items=[GetCatAmbienteOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )


@dataclass(frozen=True)
class ListCatCodigoSustentoInput:
    page: int = 1
    limit: int = 20
    codigo: str | None = None
    tipo: str | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatCodigoSustentoOutput:
    items: list[GetCatCodigoSustentoOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls,
        items: list[CatCodigoSustento],
        total: int,
        limit: int,
        page: int,
        total_pages: int,
    ) -> "ListCatCodigoSustentoOutput":
        return cls(
            items=[GetCatCodigoSustentoOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )


@dataclass(frozen=True)
class ListCatDocumentoSustentoInput:
    page: int = 1
    limit: int = 20
    codigo: int | None = None
    tipo: str | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatDocumentoSustentoOutput:
    items: list[GetCatDocumentoSustentoOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls,
        items: list[CatDocumentoSustento],
        total: int,
        limit: int,
        page: int,
        total_pages: int,
    ) -> "ListCatDocumentoSustentoOutput":
        return cls(
            items=[GetCatDocumentoSustentoOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )


@dataclass(frozen=True)
class ListCatFormaPagoInput:
    page: int = 1
    limit: int = 20
    codigo: str | None = None
    nombre: str | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatFormaPagoOutput:
    items: list[GetCatFormaPagoOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls, items: list[CatFormaPago], total: int, limit: int, page: int, total_pages: int
    ) -> "ListCatFormaPagoOutput":
        return cls(
            items=[GetCatFormaPagoOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )


@dataclass(frozen=True)
class ListCatImpuestoInput:
    page: int = 1
    limit: int = 20
    codigo: int | None = None
    impuesto: str | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatImpuestoOutput:
    items: list[GetCatImpuestoOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls, items: list[CatImpuesto], total: int, limit: int, page: int, total_pages: int
    ) -> "ListCatImpuestoOutput":
        return cls(
            items=[GetCatImpuestoOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )


@dataclass(frozen=True)
class ListCatImpuestoRetencionInput:
    page: int = 1
    limit: int = 20
    codigo: int | None = None
    descripcion: str | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatImpuestoRetencionOutput:
    items: list[GetCatImpuestoRetencionOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls,
        items: list[CatImpuestoRetencion],
        total: int,
        limit: int,
        page: int,
        total_pages: int,
    ) -> "ListCatImpuestoRetencionOutput":
        return cls(
            items=[GetCatImpuestoRetencionOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )


@dataclass(frozen=True)
class ListCatRetencionIsdInput:
    page: int = 1
    limit: int = 20
    codigo: int | None = None
    descripcion: str | None = None
    porcentaje: float | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatRetencionIsdOutput:
    items: list[GetCatRetencionIsdOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls, items: list[CatRetencionIsd], total: int, limit: int, page: int, total_pages: int
    ) -> "ListCatRetencionIsdOutput":
        return cls(
            items=[GetCatRetencionIsdOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )


@dataclass(frozen=True)
class ListCatRetencionIvaInput:
    page: int = 1
    limit: int = 20
    codigo: int | None = None
    descripcion: str | None = None
    porcentaje: float | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatRetencionIvaOutput:
    items: list[GetCatRetencionIvaOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls, items: list[CatRetencionIva], total: int, limit: int, page: int, total_pages: int
    ) -> "ListCatRetencionIvaOutput":
        return cls(
            items=[GetCatRetencionIvaOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )


@dataclass(frozen=True)
class ListCatRetencionIvaPreRentaInput:
    page: int = 1
    limit: int = 20
    codigo: int | None = None
    descripcion: str | None = None
    porcentaje: float | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatRetencionIvaPreRentaOutput:
    items: list[GetCatRetencionIvaPreRentaOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls,
        items: list[CatRetencionIvaPreRenta],
        total: int,
        limit: int,
        page: int,
        total_pages: int,
    ) -> "ListCatRetencionIvaPreRentaOutput":
        return cls(
            items=[GetCatRetencionIvaPreRentaOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )


@dataclass(frozen=True)
class ListCatRetencionRentaInput:
    page: int = 1
    limit: int = 20
    id: int | None = None
    codigo: str | None = None
    descripcion: str | None = None
    porcentaje_desde: float | None = None
    porcentaje_hasta: float | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatRetencionRentaOutput:
    items: list[GetCatRetencionRentaOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls, items: list[CatRetencionRenta], total: int, limit: int, page: int, total_pages: int
    ) -> "ListCatRetencionRentaOutput":
        return cls(
            items=[GetCatRetencionRentaOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )


@dataclass(frozen=True)
class ListCatTarifaIceInput:
    page: int = 1
    limit: int = 20
    codigo: int | None = None
    descripcion: str | None = None
    tarifa_advalorem: float | None = None
    tarifa_especifica: float | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatTarifaIceOutput:
    items: list[GetCatTarifaIceOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls, items: list[CatTarifaIce], total: int, limit: int, page: int, total_pages: int
    ) -> "ListCatTarifaIceOutput":
        return cls(
            items=[GetCatTarifaIceOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )


@dataclass(frozen=True)
class ListCatTarifaIvaInput:
    page: int = 1
    limit: int = 20
    codigo: int | None = None
    descripcion: str | None = None
    porcentaje: float | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatTarifaIvaOutput:
    items: list[GetCatTarifaIvaOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls, items: list[CatTarifaIva], total: int, limit: int, page: int, total_pages: int
    ) -> "ListCatTarifaIvaOutput":
        return cls(
            items=[GetCatTarifaIvaOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )


@dataclass(frozen=True)
class ListCatTipoComprobanteInput:
    page: int = 1
    limit: int = 20
    codigo: str | None = None
    nombre: str | None = None
    cod_portal_sri: int | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatTipoComprobanteOutput:
    items: list[GetCatTipoComprobanteOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls,
        items: list[CatTipoComprobante],
        total: int,
        limit: int,
        page: int,
        total_pages: int,
    ) -> "ListCatTipoComprobanteOutput":
        return cls(
            items=[GetCatTipoComprobanteOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )


@dataclass(frozen=True)
class ListCatTipoEmisionInput:
    page: int = 1
    limit: int = 20
    codigo: int | None = None
    descripcion: str | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatTipoEmisionOutput:
    items: list[GetCatTipoEmisionOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls, items: list[CatTipoEmision], total: int, limit: int, page: int, total_pages: int
    ) -> "ListCatTipoEmisionOutput":
        return cls(
            items=[GetCatTipoEmisionOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )


@dataclass(frozen=True)
class ListCatTipoIdentificacionInput:
    page: int = 1
    limit: int = 20
    codigo: str | None = None
    nombre: str | None = None

    def __post_init__(self) -> None:
        _validate_page_limit(self.page, self.limit)

    def to_filters(self) -> dict[str, Any]:
        return _optional_filters(self.__dict__)


@dataclass(frozen=True)
class ListCatTipoIdentificacionOutput:
    items: list[GetCatTipoIdentificacionOutput]
    total: int
    limit: int
    page: int
    total_pages: int

    @classmethod
    def from_domain(
        cls,
        items: list[CatTipoIdentificacion],
        total: int,
        limit: int,
        page: int,
        total_pages: int,
    ) -> "ListCatTipoIdentificacionOutput":
        return cls(
            items=[GetCatTipoIdentificacionOutput.from_domain(x) for x in items],
            total=total,
            limit=limit,
            page=page,
            total_pages=total_pages,
        )
