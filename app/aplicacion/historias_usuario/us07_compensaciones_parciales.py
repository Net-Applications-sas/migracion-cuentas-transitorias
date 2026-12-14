from logging import getLogger

from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.interfaces.us import HistoriaUsuario

logger = getLogger(__name__)


class CompensacionesParcialesUS07(HistoriaUsuario):
    codigo_hu = "HU07"

    def __init__(self, ctx_app: ContextoApp) -> None:
        self._ctx_app = ctx_app

    def ejecutar(self) -> None:
        return super().ejecutar()
