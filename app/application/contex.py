from dataclasses import dataclass

from app.adapters.database.sqlserver import SQLServer
from app.application.notifications.notification_service import NotificationService
from app.domain.config import Settings


@dataclass(frozen=True)
class AppContext:
    # Dependencias que cualquier historia de usuaio puede necesitar
    settings: Settings
    database: SQLServer
    notifier: NotificationService
