from __future__ import annotations

from dataclasses import dataclass

from src.domain.catalogos.value_objects.catalogo import CodigoEnteroCatalogo, CodigoTextoCatalogo
from src.domain.errors.domain_errors import DomainValidationError


@dataclass(frozen=True)
class DeleteCatAmbienteInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class DeleteCatAmbienteOutput:
    codigo: int
    deleted: bool

    @classmethod
    def success(cls, codigo: int) -> "DeleteCatAmbienteOutput":
        return cls(codigo=codigo, deleted=True)


@dataclass(frozen=True)
class DeleteCatCodigoSustentoInput:
    codigo: str

    def to_domain_key(self) -> CodigoTextoCatalogo:
        return CodigoTextoCatalogo(self.codigo)


@dataclass(frozen=True)
class DeleteCatCodigoSustentoOutput:
    codigo: str
    deleted: bool

    @classmethod
    def success(cls, codigo: str) -> "DeleteCatCodigoSustentoOutput":
        return cls(codigo=codigo, deleted=True)


@dataclass(frozen=True)
class DeleteCatDocumentoSustentoInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class DeleteCatDocumentoSustentoOutput:
    codigo: int
    deleted: bool

    @classmethod
    def success(cls, codigo: int) -> "DeleteCatDocumentoSustentoOutput":
        return cls(codigo=codigo, deleted=True)


@dataclass(frozen=True)
class DeleteCatFormaPagoInput:
    codigo: str

    def to_domain_key(self) -> CodigoTextoCatalogo:
        return CodigoTextoCatalogo(self.codigo)


@dataclass(frozen=True)
class DeleteCatFormaPagoOutput:
    codigo: str
    deleted: bool

    @classmethod
    def success(cls, codigo: str) -> "DeleteCatFormaPagoOutput":
        return cls(codigo=codigo, deleted=True)


@dataclass(frozen=True)
class DeleteCatImpuestoInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class DeleteCatImpuestoOutput:
    codigo: int
    deleted: bool

    @classmethod
    def success(cls, codigo: int) -> "DeleteCatImpuestoOutput":
        return cls(codigo=codigo, deleted=True)


@dataclass(frozen=True)
class DeleteCatImpuestoRetencionInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class DeleteCatImpuestoRetencionOutput:
    codigo: int
    deleted: bool

    @classmethod
    def success(cls, codigo: int) -> "DeleteCatImpuestoRetencionOutput":
        return cls(codigo=codigo, deleted=True)


@dataclass(frozen=True)
class DeleteCatRetencionIsdInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class DeleteCatRetencionIsdOutput:
    codigo: int
    deleted: bool

    @classmethod
    def success(cls, codigo: int) -> "DeleteCatRetencionIsdOutput":
        return cls(codigo=codigo, deleted=True)


@dataclass(frozen=True)
class DeleteCatRetencionIvaInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class DeleteCatRetencionIvaOutput:
    codigo: int
    deleted: bool

    @classmethod
    def success(cls, codigo: int) -> "DeleteCatRetencionIvaOutput":
        return cls(codigo=codigo, deleted=True)


@dataclass(frozen=True)
class DeleteCatRetencionIvaPreRentaInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class DeleteCatRetencionIvaPreRentaOutput:
    codigo: int
    deleted: bool

    @classmethod
    def success(cls, codigo: int) -> "DeleteCatRetencionIvaPreRentaOutput":
        return cls(codigo=codigo, deleted=True)


@dataclass(frozen=True)
class DeleteCatRetencionRentaInput:
    id: int

    def __post_init__(self) -> None:
        if not isinstance(self.id, int) or self.id <= 0:
            raise DomainValidationError("id debe ser entero mayor a cero.")


@dataclass(frozen=True)
class DeleteCatRetencionRentaOutput:
    id: int
    deleted: bool

    @classmethod
    def success(cls, id: int) -> "DeleteCatRetencionRentaOutput":
        return cls(id=id, deleted=True)


@dataclass(frozen=True)
class DeleteCatTarifaIceInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class DeleteCatTarifaIceOutput:
    codigo: int
    deleted: bool

    @classmethod
    def success(cls, codigo: int) -> "DeleteCatTarifaIceOutput":
        return cls(codigo=codigo, deleted=True)


@dataclass(frozen=True)
class DeleteCatTarifaIvaInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class DeleteCatTarifaIvaOutput:
    codigo: int
    deleted: bool

    @classmethod
    def success(cls, codigo: int) -> "DeleteCatTarifaIvaOutput":
        return cls(codigo=codigo, deleted=True)


@dataclass(frozen=True)
class DeleteCatTipoComprobanteInput:
    codigo: str

    def to_domain_key(self) -> CodigoTextoCatalogo:
        return CodigoTextoCatalogo(self.codigo)


@dataclass(frozen=True)
class DeleteCatTipoComprobanteOutput:
    codigo: str
    deleted: bool

    @classmethod
    def success(cls, codigo: str) -> "DeleteCatTipoComprobanteOutput":
        return cls(codigo=codigo, deleted=True)


@dataclass(frozen=True)
class DeleteCatTipoEmisionInput:
    codigo: int

    def to_domain_key(self) -> CodigoEnteroCatalogo:
        return CodigoEnteroCatalogo(self.codigo)


@dataclass(frozen=True)
class DeleteCatTipoEmisionOutput:
    codigo: int
    deleted: bool

    @classmethod
    def success(cls, codigo: int) -> "DeleteCatTipoEmisionOutput":
        return cls(codigo=codigo, deleted=True)


@dataclass(frozen=True)
class DeleteCatTipoIdentificacionInput:
    codigo: str

    def to_domain_key(self) -> CodigoTextoCatalogo:
        return CodigoTextoCatalogo(self.codigo)


@dataclass(frozen=True)
class DeleteCatTipoIdentificacionOutput:
    codigo: str
    deleted: bool

    @classmethod
    def success(cls, codigo: str) -> "DeleteCatTipoIdentificacionOutput":
        return cls(codigo=codigo, deleted=True)
