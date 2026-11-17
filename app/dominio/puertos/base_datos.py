from abc import ABC, abstractmethod
from typing import Protocol

# Tipo para una fila: una secuencia de valores (tupla/list)
FilaBaseDatos = tuple[str | int | bool | None, ...]


class CursorBaseDatos(Protocol):
    # Protocolo que cualquier cursor de BD debe cumplir.
    def ejecutar(self, consulta: str, parametros: tuple | None = None) -> None: ...
    def obtener_todas(self) -> list[FilaBaseDatos]: ...
    def cerrar(self) -> None: ...
    def ejecutar_muchos(self, consulta: str, parametros: list[tuple]) -> None: ...
    def confirmar(self) -> None: ...
    def revertir(self) -> None: ...
    def obtener_una(self) -> FilaBaseDatos | None: ...


class PuertoBaseDatos(ABC):
    @abstractmethod
    def conectar(self) -> CursorBaseDatos:
        """Método abstracto para conectar a la base de datos.
        Debe ser implementado por cualquier clase que herede de PuertoBaseDatos.
        """
        raise NotImplementedError

    @abstractmethod
    def seleccionar(
        self, consulta: str, parametros: tuple | None = None
    ) -> list[FilaBaseDatos] | None:
        """Método abstracto para obtener datos desde la base de datos.
        Debe ser implementado por cualquier clase que herede de PuertoBaseDatos.
        """
        raise NotImplementedError

    @abstractmethod
    def cerrar(self) -> None:
        """Cierra los recursos de conexión mantenidos por el adaptador.
        El llamador es responsable de invocarlo al finalizar la aplicación.
        """
        raise NotImplementedError
