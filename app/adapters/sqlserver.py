import pyodbc

from app.domain.entities.database import DatabaseModel
from app.domain.ports.database import PDataBase


class SQLServer(PDataBase):
    def __init__(self, db_config: DatabaseModel) -> None:
        self.connection_string = (
            "DRIVER={ODBC Driver 17 for SQL Server};"
            f"SERVER={db_config.ip};"
            f"Database={db_config.database};"
            f"UID={db_config.username};"
            f"PWD={db_config.password};"
            "TrustServerCertificate=yes;"
        )

    def connect(self):
        import pyodbc

        try:
            self.connection = pyodbc.connect(self.connection_string)
            self.cursor = self.connection.cursor()
            return self.cursor
        except Exception as e:
            raise ConnectionError(f"Error al conectar a la base de datos: {e}") from e

    def select(self, query: str, cursor: pyodbc.Cursor) -> list[pyodbc.Row] | None:
        cursor.execute(query)  # Make the query to manage the configuration parameters
        return cursor.fetchall()
