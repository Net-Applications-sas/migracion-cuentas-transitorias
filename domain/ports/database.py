from abc import ABC, abstractmethod

import pyodbc


# Define una interfaz para la configuración desde la base de datos
class PDataBase(ABC):
    @abstractmethod
    def connect(self) -> pyodbc.Cursor:
        """Método abstracto para conectar a la base de datos.
        Debe ser implementado por cualquier clase que herede de PDataBase.
        """
        raise NotImplementedError(
            "El método connect() debe ser implementado por la subclase."
        )

    @abstractmethod
    def select(self, query: str, cursor: pyodbc.Cursor) -> list[pyodbc.Row] | None:
        """Método abstracto para obtener la configuración desde la base de datos.
        Debe ser implementado por cualquier clase que herede de PDataBase.
        """
        raise NotImplementedError(
            "El método select() debe ser implementado por la subclase."
        )
