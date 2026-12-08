from __future__ import annotations

from dataclasses import dataclass, field, replace

from src.application.emision.dtos.factura.batch_dto import BatchOutput
from src.application.emision.dtos.factura.receive_facturas_dto import ReceiveFacturasInput
from src.application.emision.services.empresa_resolver import EmpresaResolver
from src.application.emision.specs import DocumentoSpec
from src.application.emision.use_cases.documento.upsert_documento import UpsertDocumentoUseCase
from src.application.establecimientos.ports.establecimientos_repository import EstablecimientosRepository
from src.application.logs.ports.activity_logger import ActivityLogger, NullActivityLogger
from src.application.puntos_emision.ports.puntos_emision_repository import PuntosEmisionRepository
from src.domain.errors.domain_errors import DomainValidationError
from src.domain.establecimientos.entities.establecimiento import Establecimiento
from src.domain.establecimientos.value_objects.alias import AliasEstablecimiento
from src.domain.establecimientos.value_objects.codigo import CodigoEstablecimiento
from src.domain.establecimientos.value_objects.direccion import DireccionEstablecimiento
from src.domain.puntos_emision.entities.punto_emision import PuntoEmision
from src.domain.puntos_emision.value_objects.ambiente import AmbientePuntoEmision
from src.domain.puntos_emision.value_objects.codigo import CodigoPuntoEmision
from src.domain.puntos_emision.value_objects.info_adicional import InfoAdicionalPuntoEmision
from src.domain.puntos_emision.value_objects.secuenciales import SecuencialPuntoEmision
from src.shared.result import Result

_CONTADORES = ("factura", "nota_deb", "nota_cred", "comp_ret", "liq_com", "guia_rem")


@dataclass
class ReceiveDocumentosUseCase:
    """Recibe documentos del cliente: crea estab/punto de emision si faltan y guarda cada uno como PENDIENTE."""

    spec: DocumentoSpec
    resolver: EmpresaResolver
    establecimientos_repository: EstablecimientosRepository
    puntos_emision_repository: PuntosEmisionRepository
    upsert_use_case: UpsertDocumentoUseCase
    logger: ActivityLogger = field(default_factory=NullActivityLogger)

    def execute(self, dto: ReceiveFacturasInput) -> Result[BatchOutput]:
        s = self.spec
        try:
            empresa = self.resolver.resolver_empresa(dto.scope.ruc)
            errores: list[dict] = []
            procesadas = 0
            self.logger.info(
                f"{s.codigo}.recibir.inicio", f"Recibiendo {len(dto.facturas)} {s.singular}(s)", modulo=s.codigo,
                id_empresa=empresa.id, contexto={"ruc": dto.scope.ruc, "cantidad": len(dto.facturas)},
            )

            for payload in dto.facturas:
                numero = payload.get("secuencial", "desconocido") if isinstance(payload, dict) else "desconocido"
                try:
                    self._asegurar_estab_y_punto(empresa.id, payload)
                    # Todo documento recibido arranca PENDIENTE (se regenera el XML aunque ya existiera).
                    entrada = s.input_cls.from_payload({**payload, "estado_sri": "PENDIENTE"}, empresa=empresa.id)
                    resultado = self.upsert_use_case.execute(entrada)
                    if resultado.is_failure:
                        raise DomainValidationError(resultado.error.message)
                    procesadas += 1
                    self.logger.info(
                        f"{s.codigo}.recibida",
                        f"{s.singular.capitalize()} {payload.get('estab')}-{payload.get('pto_emi')}-{numero} recibida",
                        modulo=s.codigo, clave_acceso=resultado.value.clave_acceso, id_empresa=empresa.id,
                        contexto={"accion": resultado.value.action, "pk_cliente": payload.get("pk_cliente")},
                    )
                except Exception as exc:
                    self.logger.error(
                        f"{s.codigo}.recibir.error", f"Error al recibir {s.singular} {numero}: {exc}",
                        modulo=s.codigo, id_empresa=empresa.id, exc=exc,
                        contexto={"pk_cliente": payload.get("pk_cliente") if isinstance(payload, dict) else None},
                    )
                    errores.append({
                        "documento": payload.get("pk_cliente") if isinstance(payload, dict) else None,
                        "error": f"Error al procesar {s.singular} {numero}: {exc}",
                    })

            self.logger.log(
                "warning" if errores else "info", f"{s.codigo}.recibir.fin",
                f"Recepción terminada: {procesadas} ok, {len(errores)} con error", modulo=s.codigo,
                id_empresa=empresa.id, contexto={"procesadas": procesadas, "errores": len(errores)},
            )
            return Result.ok(BatchOutput(message=f"{s.plural} recibidas", processed=procesadas, errors=errores))
        except Exception as exc:
            self.logger.error(f"{s.codigo}.recibir.fallo", f"No se pudo recibir el lote: {exc}", modulo=s.codigo, exc=exc)
            return Result.from_exception(exc)

    def _asegurar_estab_y_punto(self, id_empresa: int, payload: dict) -> None:
        codigo_estab = payload["estab"]
        estab = self.establecimientos_repository.obtener(id_empresa=id_empresa, establecimiento=codigo_estab)
        if estab is None:
            estab, _ = self.establecimientos_repository.upsert(
                Establecimiento(
                    id=None,
                    id_empresa=id_empresa,
                    establecimiento=CodigoEstablecimiento(codigo_estab),
                    alias=AliasEstablecimiento(
                        payload.get("alias_establecimiento") or f"Establecimiento {codigo_estab}"
                    ),
                    direccion=DireccionEstablecimiento(payload.get("dir_establecimiento") or "SIN DIRECCION"),
                )
            )

        contador = self.spec.punto_contador
        secuencial = int(payload["secuencial"])
        ambiente = int(payload["ambiente"])
        existentes = self.puntos_emision_repository.listar(
            id_establecimiento=estab.id, punto_emision=payload["pto_emi"], ambiente=ambiente, limit=1
        )
        if not existentes:
            info = payload.get("info_adicional_punto_emision")
            contadores = {c: SecuencialPuntoEmision(secuencial if c == contador else 0) for c in _CONTADORES}
            self.puntos_emision_repository.upsert(
                PuntoEmision(
                    id=None,
                    id_establecimiento=estab.id,
                    punto_emision=CodigoPuntoEmision(payload["pto_emi"]),
                    activo=True,
                    ambiente=AmbientePuntoEmision(ambiente),
                    info_adicional=InfoAdicionalPuntoEmision(info) if info else None,
                    **contadores,
                )
            )
        elif getattr(existentes[0], contador).valor < secuencial:
            self.puntos_emision_repository.upsert(
                replace(existentes[0], **{contador: SecuencialPuntoEmision(secuencial)})
            )
