import logging
import re
from typing import Literal

from app.aplicacion.funciones.parametros_config import ConfiguracionApp
from app.aplicacion.notificaciones.mensajes import obtener_html
from app.dominio.entidades.correo import Correo, TiposDestinatarios
from app.dominio.puertos.correo import RemitenteCorreo

logger = logging.getLogger(__name__)

EstadoEjecucion = Literal["pendiente", "error", "completado"]


class ServicioNotificacion:
    """Punto único para enviar notificaciones de inicio, error y fin
    del proceso. Cualquier historia de usuario o la tubería misma
    puede reutilizar estos métodos sin conocer detalles de EWS.
    """

    def __init__(
        self, remitente: RemitenteCorreo, config: ConfiguracionApp, to: TiposDestinatarios
    ) -> None:
        self._config, self._remitente = config, remitente
        self._copia, self._soporte = to.copia_negocio, to.soporte
        self._para = to.negocio + to.soporte

    def notificar(
        self,
        asunto: str,
        detalles: str,
        estado: EstadoEjecucion,
        adjuntos: list[str] | None = None,
        soporte: bool = False,
    ) -> None:
        """Envía una notificación por correo con el asunto, detalle y estado indicados.

        Args:
            asunto (str): asunto del correo.
            detalles (str): descripción del resultado o detalle de la ejecución.
            estado (EstadoEjecucion): estado de la ejecución (pendiente, error
                o completado).
            adjuntos (list[str] | None): rutas de los archivos a adjuntar
                (por defecto None).
            soporte (bool): si es True, el correo se envía solo al equipo de
                soporte RPA; si es False, a negocio y soporte (por defecto False).

        Returns:
            None: no retorna ningún valor.
        """
        # Se calcula localmente sin mutar el estado del servicio, para que la
        # selección de destinatarios no altere las notificaciones posteriores.
        destinatarios = self._soporte if soporte else self._para
        logger.info("Enviando notificación | asunto=%s | estado=%s", asunto, estado)
        cabecera = re.sub(r"\[.*?\]", "", asunto).strip()

        self._enviar(
            asunto=asunto,
            cuerpo=obtener_html(
                cabecera,
                detalles,
                estado,
                self._config.NOMBRE_PROCESO,
                self._config.NICKNAME_PROCESO,
            ),
            adjuntos=adjuntos,
            destinatarios=destinatarios,
        )

    def _enviar(
        self,
        asunto: str,
        cuerpo: str,
        adjuntos: list[str] | None = None,
        destinatarios: list[str] | None = None,
    ) -> None:
        correo = Correo(asunto, cuerpo, destinatarios or [], cc=self._copia, adjuntos=adjuntos)
        try:
            self._remitente.enviar(correo)
        except Exception as exc:
            # Si falla el envío del correo, no debe tumbar el proceso principal
            logger.warning("No se pudo enviar la notificación '%s', error %s", asunto, str(exc))
