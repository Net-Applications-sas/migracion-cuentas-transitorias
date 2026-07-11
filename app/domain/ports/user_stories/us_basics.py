from abc import ABC, abstractmethod

from app.lib.exceptions import NotImplementError


class UserStory(ABC):
    """Contrato que debe cumplir toda historia de usuario (US) para
    poder ser ejecutada por el Pipeline principal.
    """

    # Nombre usado en los logs y las notificaciones de error
    @property
    def nombre(self) -> str:
        return self.__class__.__name__

    @abstractmethod
    def ejecutar(self) -> None:
        """Ejecuta la lógica de negocio de la historia de usuario"""
        raise NotImplementError
