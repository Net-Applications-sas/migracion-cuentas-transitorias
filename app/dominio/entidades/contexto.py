from dataclasses import dataclass

from app.aplicacion.funciones.parametros_config import ConfiguracionApp
from app.aplicacion.notificaciones.servicio_notificacion import ServicioNotificacion
from app.dominio.puertos.base_datos import PuertoBaseDatos


@dataclass(frozen=True)
class ContextoEjecucion:
    historias_activas: list[str]
    id_ticket: int


@dataclass()
class ContextoApp:
    configuracion: ConfiguracionApp
    basedatos: PuertoBaseDatos
    notificador: ServicioNotificacion
    ctx_ejecucion: ContextoEjecucion | None = None
