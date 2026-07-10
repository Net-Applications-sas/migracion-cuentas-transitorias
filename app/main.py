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

from app.adapters.database.sqlserver import SQLServer
from app.adapters.email.ews_service import EmailSenderSettings, EWSEmailSender
from app.application.functions.config_params import ParamsDatabase
from app.domain.config import Settings
from app.domain.entities.notificacion import Email
from app.lib.logging_config import setup_logging


def main() -> None:
    settings = Settings()  # type: ignore - configuraciones de entorno desde raíz
    log_root = Path(settings.logs.root_folder)
    setup_logging(log_root / "logs_auditoria", log_root / "screenshots", level="DEBUG")
    # Obtener el logger después de realizar la configuración
    logger = logging.getLogger(__name__)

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

    # Realiza primera notificación del proceso
    config_ews = EmailSenderSettings(
        client_id=settings.ews.client_id,
        tenant_id=settings.ews.tenant_id,
        username=settings.ews.username,
        secret=settings.ews.secret,
        server=settings.ews.server,
    )
    ews_sender = EWSEmailSender(settings=config_ews)
    notificacion_inicio = Email(
        subject="Test Inicio RPA Cuenta Transitoria",
        body="""Lorem Ipsum es simplemente el texto de relleno de las imprentas y archivos de 
            texto. Lorem Ipsum ha sido el texto de relleno estándar de las industrias desde 
            el año 1500, cuando un impresor (N. del T. persona que se dedica a la imprenta) 
            desconocido usó una galería de textos y los mezcló de tal manera que logró hacer 
            un libro de textos especimen. No sólo sobrevivió 500 años, sino que tambien ingresó 
            como texto de relleno en documentos electrónicos, quedando esencialmente igual al
            original. Fue popularizado en los 60s con la creación de las hojas "Letraset", las
            cuales contenian pasajes de Lorem Ipsum, y más recientemente con software de autoedición,
            como por ejemplo Aldus PageMaker, el cual incluye versiones de Lorem Ipsum.""",
        to=["andres.silva@netapplications.com.co"],
        cc=["andres.silva@netapplications.com.co"],
    )
    try:
        ews_sender.send(email=notificacion_inicio)
    except Exception as e:
        img = logger.error(f"Error enviando notificación inicial: {e}")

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
