from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class EmpresaScope:
    """Empresa emisora sobre la que se opera, identificada por su RUC."""

    ruc: str


@dataclass(frozen=True)
class BatchOutput:
    """Resultado de un paso por lote: cuantos se procesaron y los errores por documento."""

    message: str
    processed: int = 0
    errors: list[dict] = field(default_factory=list)
