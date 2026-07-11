import logging
from pathlib import Path

from app.application.functions.config_params import DataBaseType
from app.domain.ports.user_stories.us_basics import UserStory

logger = logging.getLogger(__name__)


class DespligueAmbiente(UserStory):
    def __init__(self, config: DataBaseType) -> None:
        self.__config = config

    def ejecutar(self) -> None:
        logger.info("Iniciando despliegue de US00")

        # Desplegar configuración y dependencias basicas
        self.__folders(config=self.__config)

        logger.info("Despliegue de US00 finalizado correctamente")

    def __folders(self, config: DataBaseType) -> None:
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
    # Sección para realizar ejecuciones unitarias
    pass
