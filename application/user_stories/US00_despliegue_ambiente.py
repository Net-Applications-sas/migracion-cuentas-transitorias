import logging
from pathlib import Path

from application.functions.config_params import ParamsDatabase
from domain.ports.database import PDataBase
from lib.logging_config import setup_logging

logger = logging.getLogger(__name__)


class DespligueAmbiente:
    def __init__(self, config_loader: ParamsDatabase, database: PDataBase) -> None:
        self.config = config_loader
        self.database = database

    def desplegar(self) -> dict[str, str]:
        # 1. Realiza la configuración del sistema de logging para el proceso
        config = self.config.get_database_config(self.database)
        self.__setup_logging(config["FolderLogsBase"])
        logger.info(config["InicioEjecucionMensaje"])

        return config

    def __folders(self) -> None:
        # Crear carpetas necesarias para la ejecución del proceso
        pass

    def __setup_logging(self, log_folder: str) -> None:
        # Configura el sistema de logging para el proceso
        setup_logging(log_dir=Path(log_folder))
