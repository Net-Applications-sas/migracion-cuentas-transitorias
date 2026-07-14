from dataclasses import dataclass

from app.aplicacion.funciones.parametros_config import DiccionarioConfig
from app.aplicacion.notificaciones.servicio_notificacion import ServicioNotificacion
from app.dominio.configuracion import Configuracion
from app.dominio.puertos.base_datos import PuertoBaseDatos


@dataclass(frozen=True)
class ContextoApp:
    configuracion: Configuracion
    base_datos: PuertoBaseDatos
    notificador: ServicioNotificacion
    config: DiccionarioConfig
