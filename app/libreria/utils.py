import logging
from datetime import date, datetime

import psutil
from babel.dates import format_date
from dateutil.relativedelta import relativedelta
from holidays_co import is_holiday_date

logger = logging.getLogger(__name__)


def es_dia_habil(fecha: date | None = None) -> bool:
    """Devuelve True si la fecha es un día hábil, False en caso contrario"""
    if fecha is None:
        fecha = datetime.now().date()
    return not is_holiday_date(fecha) and fecha.weekday() < 5


def obtener_nombre_dia(fecha: date | None = None) -> str:
    """Devuelve el nombre del día de la semana para una fecha específica"""
    if fecha is None:
        fecha = datetime.now().date()
    return format_date(fecha, format="EEEE", locale="es").capitalize()


def obtener_nombre_mes(mes_anterior: int = 0) -> str:
    """Devuelve el nombre del mes anterior al actual"""
    fecha_computada = datetime.now() - relativedelta(months=mes_anterior)
    return format_date(fecha_computada, format="MMMM", locale="es").capitalize()


def obtener_proceso(nombre: str) -> int | None:
    """Obtiene el PID del proceso con el nombre especificado"""
    for p in psutil.process_iter(["username", "name", "pid"]):
        try:
            if p.info["username"] is not None and p.name().lower() == nombre.lower():
                return p.info["pid"]
        except Exception as e:
            raise ValueError(f"Error obteniendo el proceso {nombre} para el usuario: {e}") from e

    return None


def terminar_proceso(pid: int) -> None:
    """Termina el proceso indicado después de iterar todos los procesos Actuales
    Args: nombre proceso: string
    Return: None"""
    proceso = psutil.Process(pid=pid)
    proceso.terminate()
    logging.info("Proceso con PID=%s terminado correctamente", pid)
