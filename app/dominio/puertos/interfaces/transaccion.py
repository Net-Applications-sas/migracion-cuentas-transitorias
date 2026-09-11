from abc import ABC, abstractmethod


class Transaccion(ABC):
    """Contrato que debe cumplir toda transacción para poder ser ejecutada por la Tuberia principal."""

    codigo_tx: str

    # Nombre usado en los logs y las notificaciones de error
    @property
    def nombre(self) -> str:
        return self.__class__.__name__

    @abstractmethod
    def ejecutar(self) -> None:
        """Ejecuta la lógica de negocio de la transacción"""
        raise NotImplementedError
