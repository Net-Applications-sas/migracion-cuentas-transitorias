import logging

import pyodbc

from app.domain.entities.database import DatabaseModel
from app.domain.ports.database import PDataBase

logger = logging.getLogger(__name__)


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

        logger.info("Intentando conectar a SQL Server")
        try:
            self.connection = pyodbc.connect(self.connection_string)
            self.cursor = self.connection.cursor()
            logger.info("Conexión a SQL Server establecida correctamente")
            return self.cursor
        except Exception as e:
            logger.exception("Error al conectar a la base de datos")
            raise ConnectionError(f"Error al conectar a la base de datos: {e}") from e

    def select(self, query: str, cursor: pyodbc.Cursor) -> list[pyodbc.Row] | None:
        logger.debug("Ejecutando consulta SQL: %s", query)
        cursor.execute(query)  # Make the query to manage the configuration parameters
        rows = cursor.fetchall()
        logger.debug("Consulta SQL ejecutada. Filas obtenidas: %s", len(rows))
        return rows
