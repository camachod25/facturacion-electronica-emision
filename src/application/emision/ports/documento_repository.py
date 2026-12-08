from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class DocumentoFiltros:
    """Filtros del listado/reporte de facturas. `empresas` limita a los ids de empresa visibles."""

    empresas: tuple[int, ...] = ()
    emitido_a: str | None = None
    fecha_desde: date | None = None
    fecha_hasta: date | None = None
    estab: str | None = None
    pto_emi: str | None = None
    secuencial: str | None = None
    clave_acceso: str | None = None
    estados: tuple[str, ...] = ()
    ambiente: int | None = None


@dataclass(frozen=True)
class DocumentoReporteRow:
    """Una fila del reporte. Las columnas (y su orden) dependen del tipo de comprobante.

    Siempre trae `clave_acceso`, `estado_sri` y `numero`; el resto (fechas, receptor, montos) es propio del tipo.
    """

    valores: dict[str, Any]

    def __getitem__(self, columna: str) -> Any:
        return self.valores[columna]

    @property
    def numero(self) -> str:
        return self.valores["numero"]


@dataclass(frozen=True)
class DocumentoTotales:
    """Totales agregados del reporte (los nombres dependen del tipo: tot_sub_0, tot_retenido, ...)."""

    valores: dict[str, float]

    def __getitem__(self, nombre: str) -> float:
        return self.valores[nombre]


class DocumentoEmitidoRepository(ABC):
    """Operaciones comunes a todos los comprobantes emitidos (las usa el flujo generico)."""

    @abstractmethod
    def upsert(self, documento: Any) -> tuple[Any, bool]:
        """Guarda un documento (clave unica: clave_acceso) reemplazando sus detalles.

        Retorna el documento con su id y `True` si se creo, `False` si se actualizo.
        """

    @abstractmethod
    def obtener(self, id: int | None = None, clave_acceso: str | None = None, empresas: tuple[int, ...] = ()) -> Any | None:
        """Obtiene un documento por id o clave de acceso, opcionalmente limitado a unas empresas."""

    @abstractmethod
    def listar_por_estado(
        self,
        empresa: int,
        estados: tuple[str, ...] = (),
        estado_consolidacion: str | None = None,
        clave_acceso: str | None = None,
        correo_pendiente: bool = False,
    ) -> list[Any]:
        """Documentos completos de una empresa filtrados por estado SRI y/o consolidacion.

        Con `correo_pendiente` solo los que aun no tienen marca de correo enviado.
        """

    @abstractmethod
    def marcar_correo_enviado(self, documento: Any) -> None:
        """Deja constancia de que el documento ya se envio por correo (no se reenvia solo)."""

    @abstractmethod
    def actualizar_estado(self, documento: Any) -> None:
        """Persiste solo los campos de estado (estado, mensaje, fechas, rutas XML, consolidacion)."""

    @abstractmethod
    def reporte(self, filtros: DocumentoFiltros, page: int = 1, limit: int = 20) -> list[DocumentoReporteRow]:
        """Filas del reporte (ordenadas por fecha y numero, descendente)."""

    @abstractmethod
    def contar(self, filtros: DocumentoFiltros) -> int:
        """Cantidad de documentos que cumplen los filtros."""

    @abstractmethod
    def sumar_columnas(self, filtros: DocumentoFiltros, columnas: tuple[str, ...]) -> dict[str, float]:
        """Suma, sobre todos los documentos que cumplen los filtros, las columnas numericas del reporte indicadas.

        Son las mismas que trae cada fila de `reporte`, asi el total coincide con lo que se ve; una columna que el tipo
        de comprobante no tiene no aparece en el resultado.
        """

    @abstractmethod
    def totales(self, filtros: DocumentoFiltros) -> DocumentoTotales:
        """Totales agregados de los documentos que cumplen los filtros."""

    @abstractmethod
    def eliminar(self, id: int | None = None, clave_acceso: str | None = None) -> None:
        """Elimina un documento (y sus hijos) por id o clave de acceso."""

    def notas_de_credito_de(self, empresa: int, numero_factura: str) -> list["NotaDeSustento"]:
        """Las notas de credito de la empresa que modifican la factura `estab-pto-secuencial` (cualquier estado).

        Solo el repositorio de notas de credito la implementa; los demas tipos no tienen notas que los modifiquen.
        """
        return []

    def notas_de_debito_de(self, empresa: int, numero_factura: str) -> list["NotaDeSustento"]:
        """Las notas de debito de la empresa que modifican la factura `estab-pto-secuencial` (cualquier estado)."""
        return []


@dataclass(frozen=True)
class RetencionDeSustento:
    """Una retencion que retiene un documento sustento: su clave y estado."""

    clave_acceso: str
    estado_sri: str


@dataclass(frozen=True)
class NotaDeSustento:
    """Una nota que modifica una factura: su clave, estado y valor (sin impuestos mas impuestos)."""

    clave_acceso: str
    estado_sri: str
    total: Decimal
    fecha_emision: date
    numero: str

    def retenciones_de_sustento(self, empresa: int, numero_sustento: str, id_sujeto_retenido: str) -> list["RetencionDeSustento"]:
        """Las retenciones de la empresa al sujeto retenido que incluyen el documento sustento `estab-pto-secuencial`
        (cualquier estado). Solo el repositorio de retenciones la implementa."""
        return []
