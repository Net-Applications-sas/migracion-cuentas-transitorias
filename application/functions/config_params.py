"""Realizar la consulta a la tabla parametros para realizar la configuración de
la aplicación, se realiza la consulta a la tabla"""

from domain.config import Settings
from domain.ports.database import PDataBase


class ParamsDatabase:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings  # type: ignore

    def get_database_config(self, database: PDataBase) -> dict[str, str]:
        # Actualmente SQLServer es el motor de base de datos utilizado
        db = self.settings.database
        query = f"SELECT nombre, valor FROM {db.schemaa}.parametros"
        rows = database.select(query=query, cursor=database.connect())

        if rows is None:
            raise ValueError(
                "No se encontraron parámetros de configuración en la base de datos."
            )

        return {row[0]: row[1] for row in rows}
