"""Este archivo contiene el punto de entrada de cada tarea y actividad
se desarrolla con el fin de poder orquestar las actividades de cada una
de las historias de usuario

Este punto de entrada tiene unicamente las siguientes responsabilidades
- Cardar la configuración
- Configurar el sistema de logging
- Garantizar las dependencias necesarias para la ejecución
- Manejo de errores durante toda la aplicación
- Notificaciones de error, información y finalización de proceso
"""

import logging
import sys
from pathlib import Path

from application.user_stories.us00_despliegue_ambiente import DespligueAmbiente

from app.adapters.sqlserver import SQLServer
from app.application.functions.config_params import ParamsDatabase
from app.domain.config import Settings
from app.lib.logging_config import setup_logging

logger = logging.getLogger(__name__)


def main() -> None:
    settings = Settings()  # type: ignore - configuraciones de entorno desde raíz
    log_root = Path(settings.logs.root_folder)
    setup_logging(log_root / "logs_auditoria", log_root / "screenshots", level="DEBUG")

    #! Registrar log de inicio
    logger.info(settings.logs.msg_inicio)
    logger.debug("Configuración de entorno cargada")
    config_loader = ParamsDatabase(settings=settings)
    database = SQLServer(db_config=settings.database)
    # Inicia el proceso haciendo actividades de punto de entrada
    # 1. Cargar configuración de .env y de tabla de base de datos
    # 2. Escribe los logs
    # 3. Realiza las notificaciones de inicio
    config = DespligueAmbiente(
        config_loader=config_loader, database=database
    ).desplegar()

    #! Registrar log de finalización
    logger.info(settings.logs.msg_final)
    # setup_logging(settings.log_dir, settings.log_level)

    # sap = SapGuiAdapter(settings.sap)

    # try:
    #     sap.connect()
    #     workflow = ExampleWorkflow(sap=sap, settings=settings)
    #     workflow.run()
    #     return 0
    # except Exception:
    #     logger.exception("Workflow failed")
    #     return 1
    # finally:
    #     sap.close()


if __name__ == "__main__":
    sys.exit(main())
