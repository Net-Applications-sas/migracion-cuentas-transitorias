import logging
from datetime import datetime

import psutil
from dateutil.relativedelta import relativedelta

logger = logging.getLogger(__name__)


MESES = [
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
]


def obtener_nombre_mes(mes_anterior: int = 0) -> str:
    fecha_computada = datetime.now() - relativedelta(months=mes_anterior)
    return MESES[fecha_computada.month - 1]


def obtener_proceso(nombre: str) -> int | None:
    for p in psutil.process_iter(["username", "name", "pid"]):
        try:
            if p.info["username"] is not None and p.name().lower() == nombre.lower():
                return p.info["pid"]
        except Exception as e:
            raise ValueError(f"Error obteniendo el proceso {nombre} para el usuario: {e}") from e

    return None


def terminar_proceso(pid: int) -> None:
    """ "Termina el proceso indicado después de iterar todos los procesos
    Actuales

    Args: nombre proceso: string
    Return: None"""
    proceso = psutil.Process(pid=pid)
    proceso.terminate()
    logging.info("Proceso con PID=%s terminado correctamente", pid)
