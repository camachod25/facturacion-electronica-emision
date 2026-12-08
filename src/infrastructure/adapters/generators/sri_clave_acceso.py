from __future__ import annotations

from datetime import date

from src.application.emision.ports.clave_acceso_generator import ClaveAccesoGenerator
from src.domain.emision.value_objects.clave_acceso_sri import digito_verificador
from src.infrastructure.errors.infrastructure_errors import InfrastructureError

# Codigo numerico fijo, igual al del sistema anterior (las claves ya emitidas lo usan).
_NUMERIC_CODE = "09022023"


class SRIClaveAcceso(ClaveAccesoGenerator):
    """Genera la clave de acceso segun las reglas del SRI (modulo 11)."""

    @staticmethod
    def _calculate_check_digit(clave_acceso: str) -> int:
        return digito_verificador(clave_acceso)

    def generate(
        self,
        fecha_emision: date,
        cod_doc: str,
        ruc: str,
        ambiente: int,
        estab: str,
        pto_emi: str,
        secuencial: str,
        tipo_emision: int,
    ) -> str:
        try:
            clave = (
                fecha_emision.strftime("%d%m%Y")
                + str(cod_doc)
                + str(ruc)
                + str(ambiente)
                + str(estab)
                + str(pto_emi)
                + str(secuencial)
                + _NUMERIC_CODE
                + str(tipo_emision)
            )
            return clave + str(self._calculate_check_digit(clave))
        except Exception as exc:
            raise InfrastructureError("Hubo un error al generar la clave de acceso") from exc
