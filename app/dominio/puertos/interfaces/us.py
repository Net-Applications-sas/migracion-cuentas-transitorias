from abc import ABC, abstractmethod


class HistoriaUsuario(ABC):
    """Contrato que debe cumplir toda historia de usuario (US) para
    poder ser ejecutada por la Tuberia principal.
    """

    codigo_hu: str

    # Nombre usado en los logs y las notificaciones de error
    @property
    def nombre(self) -> str:
        return self.__class__.__name__

    @abstractmethod
    def ejecutar(self) -> None:
        """Ejecuta la lógica de negocio de la historia de usuario.

        Returns:
            None: no retorna ningún valor.
        """
        raise NotImplementedError
