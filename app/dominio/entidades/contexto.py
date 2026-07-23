from dataclasses import dataclass

from app.aplicacion.funciones.parametros_config import ConfiguracionApp
from app.aplicacion.notificaciones.servicio_notificacion import ServicioNotificacion
from app.dominio.configuracion import Configuracion
from app.dominio.puertos.base_datos import PuertoBaseDatos


@dataclass(frozen=True)
class ContextoEjecucion:
    historias_activas: list[str]


@dataclass(frozen=True)
class ContextoApp:
    configuracion_raiz: Configuracion
    base_datos: PuertoBaseDatos
    notificador: ServicioNotificacion
    config: ConfiguracionApp
    ctx_ejecucion: ContextoEjecucion
