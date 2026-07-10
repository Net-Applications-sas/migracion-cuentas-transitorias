import logging
from dataclasses import dataclass

from exchangelib import (
    IMPERSONATION,
    Account,
    Configuration,
    HTMLBody,
    Message,
    OAuth2Credentials,
)
from exchangelib.configuration import Version
from exchangelib.errors import EWSError
from exchangelib.version import EXCHANGE_2016

from app.domain.entities.notificacion import Email
from app.domain.ports.notificacion import EmailSender
from app.lib.exceptions import EWSEmailSenderError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EmailSenderSettings:
    client_id: str
    tenant_id: str
    username: str  # correo con dominio @colsubsidio
    secret: str
    server: str


class EWSEmailSender(EmailSender):
    def __init__(self, settings: EmailSenderSettings) -> None:
        self.__settings = settings
        self.__account = self.__build_account(settings)

    @staticmethod
    def __build_credentials(settings: EmailSenderSettings) -> OAuth2Credentials:
        return OAuth2Credentials(
            client_id=settings.client_id,
            client_secret=settings.secret,
            tenant_id=settings.tenant_id,
            # identity=Mailbox(email_address=settings.username),
        )

    @classmethod
    def __build_account(cls, settings: EmailSenderSettings) -> Account:
        config = Configuration(
            server=settings.server,
            credentials=cls.__build_credentials(settings),
            # Configuraciones de Automation usan la versión 2010
            version=Version(EXCHANGE_2016),
        )
        return Account(
            primary_smtp_address=settings.username,
            config=config,
            access_type=IMPERSONATION,
        )

    def send(self, email: Email) -> None:
        message = Message(
            account=self.__account,
            subject=email.subject,
            body=HTMLBody(email.body),
            to_recipients=email.to,
            cc_recipients=email.cc or [],
        )

        try:
            message.send()
        except EWSError as exc:
            logger.error(
                "Fallo al enviar correo '%s' a %s: %s", email.subject, email.to, exc
            )
            raise EWSEmailSenderError(
                f"No se pudo enviar el correo '{email.subject}'"
            ) from exc

        logger.info("Correo '%s' enviado a %s", email.subject, email.to)
