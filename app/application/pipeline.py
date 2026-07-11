import logging

from app.application.functions.config_params import DataBaseType
from app.application.notifications.notification_service import NotificationService
from app.domain.ports.user_stories.us_basics import UserStory

logger = logging.getLogger(__name__)


class Pipeline:
    """Ejecuta una lista de historias de usuario en orden, notificando
    inicio, errores y fin del proceso completo.
    """

    def __init__(
        self,
        user_stories: list[UserStory],
        notifier: NotificationService,
        config: DataBaseType,
    ) -> None:
        self.__config = config
        self.__user_stories = user_stories
        self.__notifier = notifier

    def run(self) -> int:
        self.__notifier.notificar(
            subject=str(self.__config["MensajeNotificacionInicio"]),
            detalles=(
                "El proceso RPA ha iniciado correctamente. "
                "Durante la ejecución, se informará el estado del proceso, "
                "incluyendo su finalización o cualquier error que pueda presentarse."
            ),
            estado="pendiente",
        )

        exit_code = 0

        for us in self.__user_stories:
            logger.info("Ejecutando historia de usuario: %s", us.nombre)
            try:
                us.ejecutar()
            except Exception as exc:
                logger.exception("Fallo en la historia de usuario '%s'", us.nombre)
                self.__notifier.notificar(
                    subject=str(self.__config["MensajeNotificacionError"]),
                    detalles=(
                        "El proceso RPA finalizó debido a un error durante la ejecución. "  # noqa: E501
                        "Revise el detalle del error en el registro correspondiente e intente nuevamente si es necesario."  # noqa: E501
                        f"Detalle del error: error en {us.nombre} - {str(exc)}"
                    ),
                    estado="error",
                )
                exit_code = 1
                break

        self.__notifier.notificar(
            subject=str(self.__config["MensajeNotificacionFin"]),
            detalles=(
                "El proceso RPA ha finalizado correctamente. "
                "Todas las tareas programadas se completaron. "
                "Por favor revise el historial de mensajes para los resultados. "
            ),
            estado="completado",
        )
        return exit_code  # para informar al os el resultado final
