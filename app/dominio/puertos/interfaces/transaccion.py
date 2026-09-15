from abc import ABC, abstractmethod
from pathlib import Path


class Transaccion(ABC):
    """Contrato que debe cumplir toda transacción para poder ser ejecutada por la Tuberia principal."""

    codigo_tx: str

    # Nombre usado en los logs y las notificaciones de error
    @property
    def nombre(self) -> str:
        return self.__class__.__name__

    @abstractmethod
    def ejecutar(self) -> Path:
        """Ejecuta la lógica de negocio de la transacción"""
        raise NotImplementedError

    @abstractmethod
    def finalizar(self) -> None:
        """Finaliza la transacción, liberando recursos y cerrando conexiones"""
        raise NotImplementedError
