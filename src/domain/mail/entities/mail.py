from __future__ import annotations

from dataclasses import dataclass, field

from src.domain.errors.domain_errors import DomainValidationError
from src.domain.files.entities.file import File
from src.domain.mail.value_objects.contacto import CorreoElectronico, NombreDestinatario
from src.domain.mail.value_objects.contenido import AsuntoCorreo, CuerpoCorreo


@dataclass(frozen=True)
class DestinatarioCorreo:
    correo: CorreoElectronico
    nombre: NombreDestinatario | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.correo, CorreoElectronico):
            raise DomainValidationError("correo debe ser de tipo CorreoElectronico.")
        if self.nombre is not None and not isinstance(self.nombre, NombreDestinatario):
            raise DomainValidationError("nombre debe ser de tipo NombreDestinatario.")


@dataclass
class Mail:
    asunto: AsuntoCorreo
    cuerpo: CuerpoCorreo
    destinatarios: list[DestinatarioCorreo]
    cc: list[DestinatarioCorreo] = field(default_factory=list)
    bcc: list[DestinatarioCorreo] = field(default_factory=list)
    adjuntos: list[File] = field(default_factory=list)
    responder_a: CorreoElectronico | None = None
    es_html: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.asunto, AsuntoCorreo):
            raise DomainValidationError("asunto debe ser de tipo AsuntoCorreo.")
        if not isinstance(self.cuerpo, CuerpoCorreo):
            raise DomainValidationError("cuerpo debe ser de tipo CuerpoCorreo.")
        if not isinstance(self.es_html, bool):
            raise DomainValidationError("es_html debe ser booleano.")
        if self.responder_a is not None and not isinstance(self.responder_a, CorreoElectronico):
            raise DomainValidationError("responder_a debe ser de tipo CorreoElectronico.")

        self._validar_destinatarios(self.destinatarios, "destinatarios", obligatorios=True)
        self._validar_destinatarios(self.cc, "cc")
        self._validar_destinatarios(self.bcc, "bcc")
        self._validar_adjuntos(self.adjuntos)

    @staticmethod
    def _validar_destinatarios(
        items: object,
        campo: str,
        obligatorios: bool = False,
    ) -> None:
        if not isinstance(items, list):
            raise DomainValidationError(f"{campo} debe ser una lista.")
        if obligatorios and not items:
            raise DomainValidationError(f"{campo} debe contener al menos un destinatario.")
        for item in items:
            if not isinstance(item, DestinatarioCorreo):
                raise DomainValidationError(
                    f"Todos los elementos de {campo} deben ser de tipo DestinatarioCorreo."
                )

    @staticmethod
    def _validar_adjuntos(items: object) -> None:
        if not isinstance(items, list):
            raise DomainValidationError("adjuntos debe ser una lista.")
        for item in items:
            if not isinstance(item, File):
                raise DomainValidationError("Todos los adjuntos deben ser de tipo File.")
