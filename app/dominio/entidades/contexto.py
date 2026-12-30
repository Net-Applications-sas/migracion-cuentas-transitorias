from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from app.aplicacion.funciones.parametros_config import ConfiguracionApp
from app.aplicacion.notificaciones.servicio_notificacion import ServicioNotificacion
from app.dominio.puertos.base_datos import PuertoBaseDatos


@dataclass(frozen=True)
class FilaCalendario:
    mes: str
    fecha_procesar_bot: datetime | None  # columna G
    informe_extemporaneo: datetime | None  # columna J


class TipoReporte(StrEnum):
    CIERRE = "CIERRE"
    BASE = "BASE"
    EXTEMPORANEO = "EXTEMPORANEO"


@dataclass(frozen=True)
class ParametrosReporte:
    tipo: TipoReporte
    fecha: datetime  # ddMMyyyy -> PA_STIDA del reporte diario
    generar_extemporaneo: bool
    fecha_extemporaneo: datetime | None  # ddMMyyyy -> PA_STIDA del EXTM


@dataclass(frozen=True)
class ContextoEjecucion:
    historias_activas: list[str]
    id_ticket: int
    parametros_reporte: ParametrosReporte
    ejecutar_compensaciones: bool = True  # Por defecto, se ejecutan las compensaciones al final


@dataclass()
class ContextoApp:
    configuracion: ConfiguracionApp
    basedatos: PuertoBaseDatos
    notificador: ServicioNotificacion
    ctx_ejecucion: ContextoEjecucion | None = None
