from __future__ import annotations

from dataclasses import dataclass, field

from src.application.emision.dtos.factura.batch_dto import EmpresaScope
from src.application.emision.services.documento_services import DocumentoServices
from src.application.logs.ports.activity_logger import ActivityLogger, NullActivityLogger
from src.shared.result import Result


@dataclass(frozen=True)
class ReprocesoTipoOutput:
    enviados_sri: int = 0
    validados_sri: int = 0
    correos: int = 0
    errores: int = 0


@dataclass(frozen=True)
class ReprocesoEmpresaOutput:
    ruc: str
    por_tipo: dict[str, ReprocesoTipoOutput]

    @property
    def errores(self) -> int:
        return sum(t.errores for t in self.por_tipo.values())


@dataclass
class ReprocesarPendientesEmpresaUseCase:
    """Retoma los comprobantes de una empresa que quedaron a medio camino.

    Corre, para cada tipo de comprobante, los pasos posteriores a la generacion del XML:
    enviar al SRI (XML_GENERADO) -> validar en el SRI (RECIBIDA/DEVUELTA) -> correo (AUTORIZADO sin correo enviado).
    No recibe ni firma documentos ni consolida: eso lo hace el cliente.
    Un fallo en un paso o en un tipo no detiene a los demas.
    """

    servicios: dict[str, DocumentoServices]
    logger: ActivityLogger = field(default_factory=NullActivityLogger)

    def execute(self, ruc: str) -> Result[ReprocesoEmpresaOutput]:
        try:
            scope = EmpresaScope(ruc=ruc)
            por_tipo: dict[str, ReprocesoTipoOutput] = {}
            for tipo, svc in self.servicios.items():
                pasos = (
                    ("enviar_sri", lambda svc=svc: svc.send_sri.execute(scope)),
                    ("validar_sri", lambda svc=svc: svc.authorize.execute(scope)),
                    ("correo", lambda svc=svc: svc.send_email.execute(scope, requerir_documentos=False)),
                )
                procesados: dict[str, int] = {}
                errores = 0
                for nombre, paso in pasos:
                    resultado = paso()
                    if resultado.is_failure:
                        errores += 1
                        self.logger.error(
                            f"{svc.spec.codigo}.reproceso.paso_fallido",
                            f"Reproceso de {svc.spec.plural} de {ruc}: falló '{nombre}': {resultado.error.message}",
                            modulo=svc.spec.codigo, contexto={"ruc": ruc, "paso": nombre, "codigo": resultado.error.code},
                        )
                        continue
                    procesados[nombre] = resultado.value.processed
                    errores += len(resultado.value.errors)
                por_tipo[tipo] = ReprocesoTipoOutput(
                    enviados_sri=procesados.get("enviar_sri", 0),
                    validados_sri=procesados.get("validar_sri", 0),
                    correos=procesados.get("correo", 0),
                    errores=errores,
                )
            return Result.ok(ReprocesoEmpresaOutput(ruc=ruc, por_tipo=por_tipo))
        except Exception as exc:
            return Result.from_exception(exc)
