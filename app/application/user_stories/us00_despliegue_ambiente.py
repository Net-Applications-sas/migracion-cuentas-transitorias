import logging
from pathlib import Path
from typing import Any

from app.application.functions.config_params import ParamsDatabase
from app.domain.ports.user_stories.us_basics import UserStory

logger = logging.getLogger(__name__)


class DespligueAmbiente(UserStory):
    def __init__(self, config: dict[str, Any]) -> None:
        self.__config = config

    def ejecutar(self) -> None:
        logger.info("Iniciando despliegue de US00")

        # Desplegar configuración y dependencias basicas
        self.__folders(config=self.__config)

        logger.info("Despliegue de US00 finalizado correctamente")

    def __folders(self, config: dict) -> None:
        # Crear carpetas necesarias para la ejecución del proceso
        # Carpetas locales de ejecución
        root = config["FolderLocal"]
        temp = f"{root}\\{config['RutaTemporales']}"

        carpetas_a_crear: tuple = (temp,)

        for carpeta in carpetas_a_crear:
            if not (path := Path(carpeta)).exists():
                path.mkdir(parents=True, exist_ok=True)
                logger.info("Carpeta creada correctamente: %s", path)
            else:
                logger.debug("La carpeta ya existe: %s", path)


# El siguiente código es usado para realizar ejecuciones en el mismo archivo
if __name__ == "__main__":
    from app.adapters.database.sqlserver import SQLServer
    from app.domain.config import Settings

    settings = Settings()  # type: ignore - configuraciones de entorno
    config_loader = ParamsDatabase(settings=settings)
    database = SQLServer(db_config=settings.database)
