from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.application.empresas.ports.empresas_repository import EmpresasRepository
from src.application.emision.ports.clave_acceso_generator import ClaveAccesoGenerator
from src.application.emision.ports.documento_repository import DocumentoEmitidoRepository
from src.application.emision.specs import DocumentoSpec
from src.domain.errors.domain_errors import EntityNotFoundError
from src.shared.result import Result


@dataclass(frozen=True)
class UpsertDocumentoOutput:
    action: str
    id: int
    clave_acceso: str
    numero_comprobante: str


@dataclass
class UpsertDocumentoUseCase:
    """Guarda (crea o reemplaza) un documento generando su clave de acceso."""

    spec: DocumentoSpec
    repository: DocumentoEmitidoRepository
    clave_acceso_generator: ClaveAccesoGenerator
    empresas_repository: EmpresasRepository

    def execute(self, dto: Any) -> Result[UpsertDocumentoOutput]:
        try:
            empresa = self.empresas_repository.obtener(id=int(dto.empresa))
            if empresa is None:
                raise EntityNotFoundError("Empresa", dto.empresa)

            # Se arma primero con una clave provisional para validar y fijar fecha/estab/secuencial.
            borrador = dto.to_domain(clave_acceso="0" * 49)
            clave_acceso = self.clave_acceso_generator.generate(
                fecha_emision=borrador.fecha_emision,
                cod_doc=borrador.cod_doc.valor,
                ruc=str(empresa.ruc),
                ambiente=borrador.ambiente.valor,
                estab=borrador.estab.valor,
                pto_emi=borrador.pto_emi.valor,
                secuencial=borrador.secuencial.valor,
                tipo_emision=borrador.tipo_emision.valor,
            )
            guardado, creado = self.repository.upsert(dto.to_domain(clave_acceso=clave_acceso))
            return Result.ok(
                UpsertDocumentoOutput(
                    action="created" if creado else "updated",
                    id=guardado.id,
                    clave_acceso=guardado.clave_acceso.valor,
                    numero_comprobante=(
                        f"{guardado.cod_doc.valor}-{guardado.estab.valor}-"
                        f"{guardado.pto_emi.valor}-{guardado.secuencial.valor}"
                    ),
                )
            )
        except Exception as exc:
            return Result.from_exception(exc)
