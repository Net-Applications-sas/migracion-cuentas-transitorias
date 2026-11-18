import logging
from pathlib import Path
from typing import Any

from exchangelib import (
    IMPERSONATION,
    Account,
    Configuration,
    FileAttachment,
    HTMLBody,
    Message,
    OAuth2Credentials,
)
from exchangelib.configuration import Version
from exchangelib.errors import EWSError
from exchangelib.version import EXCHANGE_2016

from app.dominio.entidades.correo import ConfigRemitenteCorreo, Correo
from app.dominio.puertos.correo import RemitenteCorreo
from app.libreria.excepciones import ErrorRemitenteEWS

logger = logging.getLogger(__name__)


class CredencialesOAuth2Cliente(OAuth2Credentials):
    def session_params(self) -> dict[str, Any]:
        """Construye los parámetros de sesión OAuth2 para la conexión EWS.

        Returns:
            dict[str, Any]: parámetros de sesión con el token de acceso.
        """
        return {"token": self.access_token}

    def refresh(self, session: Any) -> None:
        """Invalida el token de acceso actual para forzar una nueva autenticación.

        Args:
            session (Any): sesión de la que se solicita refrescar el token.

        Returns:
            None: no retorna ningún valor.
        """
        self.access_token = None


class RemitenteCorreoEWS(RemitenteCorreo):
    def __init__(self, configuracion: ConfigRemitenteCorreo) -> None:
        self._configuracion = configuracion
        self._cuenta = self._construir_cuenta(configuracion)

    @staticmethod
    def _construir_credenciales(configuracion: ConfigRemitenteCorreo) -> CredencialesOAuth2Cliente:
        return CredencialesOAuth2Cliente(
            client_id=configuracion.id_cliente,
            client_secret=configuracion.secreto,
            tenant_id=configuracion.id_tenant,
        )

    @classmethod
    def _construir_cuenta(cls, configuracion: ConfigRemitenteCorreo) -> Account:
        config = Configuration(
            server=configuracion.servidor,
            credentials=cls._construir_credenciales(configuracion),
            version=Version(EXCHANGE_2016),
        )
        return Account(
            primary_smtp_address=configuracion.usuario,
            config=config,
            access_type=IMPERSONATION,
        )

    def enviar(self, correo: Correo) -> None:
        """Envía un correo en formato HTML mediante EWS, adjuntando los
        archivos indicados si existen.

        Args:
            correo (Correo): value object con asunto, cuerpo, destinatarios
                y adjuntos del correo a enviar.

        Returns:
            None: no retorna ningún valor.

        Raises:
            ErrorRemitenteEWS: si el envío del correo falla por un error de EWS.
        """
        mensaje = Message(
            account=self._cuenta,
            subject=correo.asunto,
            body=HTMLBody(correo.cuerpo),
            to_recipients=correo.para,
            cc_recipients=correo.cc or [],
        )
        # Adjuntar archivos si son proporcionados
        if correo.adjuntos:
            for ruta in correo.adjuntos:
                # Convertir a tipo especial para poder adjuntar
                if not Path(ruta).exists():
                    logger.warning("El archivo adjunto no existe: %s", ruta)
                    continue

                with open(ruta, "rb") as archivo:
                    mensaje.attach(FileAttachment(name=Path(ruta).name, content=archivo.read()))

        try:
            mensaje.send()
        except EWSError as exc:
            logger.error("Fallo al enviar correo '%s' a %s: %s", correo.asunto, correo.para, exc)
            raise ErrorRemitenteEWS(f"No se pudo enviar el correo '{correo.asunto}'") from exc

        logger.info("Correo '%s' enviado a %s", correo.asunto, correo.para)
