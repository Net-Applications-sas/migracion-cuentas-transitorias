import logging
from pathlib import Path

from app.aplicacion.funciones.parametros_config import DiccionarioConfig
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario

logger = logging.getLogger(__name__)


class ConfiguracionEntorno(HistoriaUsuario):
    def __init__(self, config: DiccionarioConfig) -> None:
        self._config = config

    def ejecutar(self) -> None:
        logger.info("Iniciando despliegue de US00")
        self._crear_carpetas(config=self._config)

        logger.info("Despliegue de US00 finalizado correctamente")

    def _crear_carpetas(self, config: DiccionarioConfig) -> None:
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
