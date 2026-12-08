from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from src.domain.mail.entities.mail import Mail

class MailSender(ABC):
    """Puerto de salida para enviar correos."""

    @abstractmethod
    def send_mail(
        self,
        mail: Mail,
        template: str,
        logo: str,
        context: Optional[dict] = None
    ) -> None:
        """Funcion para enviar correos."""