from dataclasses import dataclass

from app.application.functions.config_params import DataBaseType
from app.application.notifications.notification_service import NotificationService
from app.domain.config import Settings
from app.domain.ports.database import PDataBase


@dataclass(frozen=True)
class AppContext:
    # Dependencias que cualquier historia de usuaio puede necesitar
    settings: Settings
    database: PDataBase
    notifier: NotificationService
    config: DataBaseType
