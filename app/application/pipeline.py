import logging
from typing import Any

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
        config: dict[str, Any],
    ) -> None:
        self.__config = config
        self.__user_stories = user_stories
        self.__notifier = notifier

    def run(self) -> int:
        self.__notifier.notificar(
            # todo: obtener mensaje de inicio desde las configuraciones
            subject="Inicio proceso RPA cuenta transitoria",
            detalles="Proceso iniciado",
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
                    subject=f"Error ejecutando '{us.nombre}'",
                    detalles=str(exc),
                    estado="error",
                )
                exit_code = 1
                break

        self.__notifier.notificar(
            # todo: obtener mensaje de fin desde las configuraciones
            subject="Inicio proceso RPA cuenta transitoria",
            detalles="Proceso terminado correctamente",
            estado="completado",
        )
        return exit_code  # para informar al os el resultado final
