import logging

from app.aplicacion.funciones.parametros_config import ConfiguracionApp
from app.aplicacion.notificaciones.servicio_notificacion import ServicioNotificacion
from app.dominio.configuracion import Configuracion
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario

logger = logging.getLogger(__name__)


class Tuberia:
    """Ejecuta una lista de historias de usuario en orden, notificando
    inicio, errores y fin del proceso completo.
    """

    def __init__(
        self,
        historias_usuario: list[HistoriaUsuario],
        notificador: ServicioNotificacion,
        config: ConfiguracionApp,
        config_raiz: Configuracion,
    ) -> None:
        self._config = config
        self._historias_usuario = historias_usuario
        self._notificador = notificador
        self._config_raiz = config_raiz

    def ejecutar(self) -> int:
        # Mensaje necesario para tracking de resultados
        logger.info(self._config_raiz.logs.mensaje_inicio)
        # self._notificador.notificar(
        #     asunto=str(self._config.NOTIFICACION_INICIO),
        #     detalles=(
        #         "El proceso RPA ha iniciado correctamente. "
        #         "Durante la ejecución, se informará el estado del proceso, "
        #         "incluyendo su finalización o cualquier error que pueda presentarse."
        #     ),
        #     estado="pendiente",
        # )

        codigo_salida = 0

        for hu in self._historias_usuario:
            logger.info("Ejecutando historia de usuario: %s", hu.nombre)
            try:
                hu.ejecutar()  # Se ejecuta el contenido principal de cada hu
            except Exception as exc:
                logger.error("Error en la historia de usuario '%s'", hu.nombre)
                logger.error("Mensaje de error %s", str(exc))
                self._notificador.notificar(
                    asunto=str(self._config.NOTIFICACION_ERROR),
                    detalles=(
                        "El proceso RPA finalizó debido a un error durante la ejecución. "  # noqa: E501
                        "Revise el detalle del error en el registro correspondiente e intente nuevamente si es necesario. "  # noqa: E501
                        f"Detalle del error: error en {hu.nombre} - {str(exc)}"
                    ),
                    estado="error",
                )
                codigo_salida = 1
                break

        # self._notificador.notificar(
        #     asunto=str(self._config.NOTIFICACION_FIN),
        #     detalles=(
        #         "El proceso RPA ha finalizado correctamente. "
        #         "Todas las tareas programadas se completaron. "
        #         "Por favor revise el historial de mensajes para los resultados. "
        #     ),
        #     estado="completado",
        # )
        logger.info(self._config_raiz.logs.mensaje_final)

        return codigo_salida
