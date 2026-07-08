import logging
from pathlib import Path

from app.application.functions.config_params import ParamsDatabase
from app.domain.ports.database import PDataBase
from app.lib.logging_config import setup_logging

logger = logging.getLogger(__name__)


class DespligueAmbiente:
    def __init__(self, config_loader: ParamsDatabase, database: PDataBase) -> None:
        self.config = config_loader
        self.database = database

    def desplegar(self) -> dict:
        logger.info("Iniciando despliegue de US00")
        logger.debug("Solicitando configuración desde la base de datos")

        config = self.config.get_database_config(self.database)
        logger.info("Configuración cargada correctamente desde la base de datos")
        logger.debug("Parámetros obtenidos: %s", list(config.keys()))

        log_folder = f"{config['FolderLogsBase']}/{config['LogsAuditoria']}"
        logger.info("Configurando logging en: %s", log_folder)
        self.__setup_logging(config=config)
        logger.info(config["InicioEjecucionMensaje"])

        self.__folders(config=config)

        logger.info("Despliegue de US00 finalizado correctamente")
        return config

    def __folders(self, config: dict) -> None:
        # Crear carpetas necesarias para la ejecución del proceso
        # Carpetas locales de ejecución
        root = config["FolderLocal"]
        temp = f"{root}\\{config['RutaTemporales']}"
        # Carpetas de logs para la auditoria
        logs = config["FolderLogsBase"]
        screenshots = f"{logs}\\{config['Screenshots']}"
        auditoria = f"{logs}\\{config['LogsAuditoria']}"

        carpetas_a_crear: tuple = (temp, logs, screenshots, auditoria)

        for carpeta in carpetas_a_crear:
            if not (path := (Path(carpeta)).exists):
                path.mkdir(parents=True, exist_ok=True)
                logger.info("Carpeta creada correctamente: %s", path)
            else:
                logger.debug("La carpeta ya existe: %s", path)

    def __setup_logging(self, config: dict) -> None:
        # Configura el sistema de logging para el proceso
        auditoria = Path(config["FolderLogsBase"]) / config["LogsAuditoria"]
        screenshot = Path(config["FolderLogsBase"]) / config["Screenshots"]
        setup_logging(auditoria, screenshot, level=config["NivelDeLog"])


# El siguiente código es usado para realizar ejecuciones en el mismo archivo
if __name__ == "__main__":
    from app.adapters.sqlserver import SQLServer
    from app.domain.config import Settings

    settings = Settings()  # type: ignore - configuraciones de entorno
    config_loader = ParamsDatabase(settings=settings)
    database = SQLServer(db_config=settings.database)
    DespligueAmbiente(config_loader=config_loader, database=database).desplegar()
