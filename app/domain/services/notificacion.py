from app.domain.entities.notificacion import Email
from app.domain.ports.notificacion import EmailSender


class ServicioNotificacion:
    def __init__(self, email_sender: EmailSender) -> None:
        self.sender = email_sender

    def enviar_notificacion(self, email: Email):
        self.sender.send(email=email)
