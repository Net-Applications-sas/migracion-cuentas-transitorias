import logging
from typing import Literal

from app.aplicacion.funciones.parametros_config import DiccionarioConfig
from app.aplicacion.notificaciones.mensajes import obtener_html
from app.dominio.entidades.correo import Correo
from app.dominio.puertos.correo import RemitenteCorreo

logger = logging.getLogger(__name__)

EstadoEjecucion = Literal["pendiente", "error", "completado"]


class ServicioNotificacion:
    """Punto único para enviar notificaciones de inicio, error y fin
    del proceso. Cualquier historia de usuario o la tubería misma
    puede reutilizar estos métodos sin conocer detalles de EWS.
    """

    def __init__(
        self,
        remitente: RemitenteCorreo,
        config: DiccionarioConfig,
        para: list[str],
        cc: list[str] | None = None,
    ) -> None:
        self._config = config
        self._remitente = remitente
        self._destinatarios = para
        self._copia = cc

    def _enviar(self, asunto: str, cuerpo: str) -> None:
        correo = Correo(
            asunto=asunto, cuerpo=cuerpo, para=self._destinatarios, cc=self._copia
        )
        try:
            self._remitente.enviar(correo)
        except Exception:
            # Si falla el envío del correo, no debe tumbar el proceso principal
            logger.exception("No se pudo enviar la notificación '%s'", asunto)

    def notificar(self, asunto: str, detalles: str, estado: EstadoEjecucion) -> None:
        self._enviar(
            asunto=asunto,
            cuerpo=obtener_html(
                titulo=asunto,
                descripcion=detalles,
                estado=estado,
                nombre=str(self._config["NombreFormalProceso"]),
                apodo=str(self._config["NickNameProceso"]),
            ),
        )
