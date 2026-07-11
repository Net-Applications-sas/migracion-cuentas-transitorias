import logging
from pathlib import Path

from app.adapters.database.sqlserver import SQLServer
from app.adapters.email.ews_service import EmailSenderSettings, EWSEmailSender
from app.application.contex import AppContext
from app.application.functions.config_params import ParamsDatabase
from app.application.notifications.notification_service import NotificationService
from app.domain.config import Settings
from app.lib.logging_config import setup_logging

logger = logging.getLogger(__name__)


def bootstrap() -> AppContext:
    """Carga configuración, prepara logging y construye las
    dependencias compartidas por todas las historias de usuario.
    """
    settings = Settings()  # type: ignore - configuración de entorno desde raíz

    log_root = Path(settings.logs.root_folder)
    setup_logging(log_root / "logs_auditoria", log_root / "screenshots", level="DEBUG")
    logger.debug("Configuración de entorno cargada")

    database = SQLServer(db_config=settings.database)

    ews_settings = EmailSenderSettings(
        client_id=settings.ews.client_id,
        tenant_id=settings.ews.tenant_id,
        username=settings.ews.username,
        secret=settings.ews.secret,
        server=settings.ews.server,
    )
    notifier = NotificationService(
        sender=EWSEmailSender(settings=ews_settings),
    )

    params_db = ParamsDatabase(settings=settings)
    config = params_db.get_database_config(database)
    logger.info("Configuración cargada correctamente desde la base de datos")
    logger.debug("Cantidad de parámetros obtenidos: %s", len(list(config.keys())))

    return AppContext(
        settings=settings,
        database=database,
        notifier=notifier,
        config=config,
    )
