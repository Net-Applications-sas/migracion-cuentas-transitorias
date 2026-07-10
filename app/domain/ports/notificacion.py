from abc import ABC, abstractmethod

from app.domain.entities.notificacion import Email
from app.lib.exceptions import EmailSenderError


class EmailSender(ABC):
    @abstractmethod
    def send(self, email: Email) -> None:
        raise EmailSenderError(
            "Ha ocurrido un error no esperado enviando el la notificación"
        )
