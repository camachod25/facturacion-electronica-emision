from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.application.empresas.ports.empresas_repository import EmpresasRepository
from src.application.emision.dtos.factura.get_factura_dto import GetFacturaInput, GetFacturaOutput
from src.application.emision.ports.emision_repository import EmisionRepository
from src.application.emision.services.ride_builder import RideBuilder
from src.application.files.ports.file_storage import FileStorage
from src.domain.errors.domain_errors import DomainValidationError, EntityNotFoundError
from src.shared.result import Result

@dataclass
class GetFacturaUseCase:
    repository: EmisionRepository
    file_storage: FileStorage
    ride_builder: RideBuilder
    empresas_repository: EmpresasRepository | None = None

    def execute(self, dto: GetFacturaInput) -> Result[GetFacturaOutput]:
        try:
            if dto.incluir_xml and dto.incluir_ride:
                raise DomainValidationError(
                    "Solo puede solicitar un archivo entre el XML o el RIDE."
                )

            factura = self.repository.obtener(id=dto.id, clave_acceso=dto.clave_acceso)
            if factura is None:
                raise EntityNotFoundError("Factura", dto.clave_acceso if dto.clave_acceso is not None else dto.id)

            out = GetFacturaOutput.from_domain(factura)

            if dto.incluir_xml:
                if factura.estado_sri.valor == "AUTORIZADO":
                    xml_file = self._resolve_xml_file(factura)
                    if xml_file is not None:
                        payload = dict(out.__dict__)
                        payload["xml"] = xml_file.b64
                        payload["mime_type"] = xml_file.mime_type
                        out = GetFacturaOutput(**payload)

            if dto.incluir_ride:
                if factura.estado_sri.valor == "AUTORIZADO":
                    ruta = factura.xml_autorizado
                    if ruta is None or not str(ruta).strip():
                        raise DomainValidationError("No se pudo obtener el XML para generar el RIDE.")

                    empresa = self.empresas_repository.obtener(id=factura.empresa)
                    ride_b64 = self.ride_builder.build_desde_storage(
                        str(ruta), empresa.logo.valor if empresa else None, factura.clave_acceso.valor
                    )

                    payload = dict(out.__dict__)
                    payload["ride"] = ride_b64
                    payload["mime_type"] = "application/pdf"
                    out = GetFacturaOutput(**payload)

            return Result.ok(out)
        except Exception as exc:
            return Result.from_exception(exc)

    def _resolve_xml_file(self, factura) -> Any | None:
        ruta = factura.xml_autorizado
        if ruta is None or not str(ruta).strip():
            return None
        return self.file_storage.download_file(ruta)
