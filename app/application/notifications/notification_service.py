import logging
from typing import Literal

from app.application.notifications.messages import get_html
from app.domain.entities.notificacion import Email
from app.domain.ports.notificacion import EmailSender

logger = logging.getLogger(__name__)


class NotificationService:
    """Punto único para enviar notificaciones de inicio, error y fin
    del proceso. Cualquier historia de usuario o el pipeline mismo
    puede reutilizar estos métodos sin conocer detalles de EWS.
    """

    def __init__(self, sender: EmailSender) -> None:
        self.__sender = sender
        self.__destinatarios = []  # Lista de destinatarios según tabla notificaciones
        self.__copia = []  # Lista de usuarios en copia según tabla notificaciones

    def __enviar(self, subject: str, body: str) -> None:
        email = Email(
            subject=subject, body=body, to=self.__destinatarios, cc=self.__copia
        )
        try:
            self.__sender.send(email)
        except Exception:
            # Si falla el envío del correo, no debe tumbar el proceso principal
            logger.exception("No se pudo enviar la notificación '%s'", subject)

    def notificar(
        self,
        subject: str,
        detalles: str,
        estado: Literal["pendiente", "error", "exitoso"],
    ) -> None:
        self.__enviar(
            subject=subject,
            body=get_html(titulo=subject, descripcion=detalles, estado=estado),
        )
