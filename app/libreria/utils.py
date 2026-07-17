import logging

import psutil

logger = logging.getLogger(__name__)


def obtener_proceso(nombre: str) -> int | None:
    for p in psutil.process_iter(["username", "name", "pid"]):
        try:
            if p.info["username"] is not None and p.name().lower() == nombre.lower():
                return p.info["pid"]
        except Exception as e:
            raise ValueError(
                f"Error obteniendo el proceso {nombre} para el usuario: {e}"
            ) from e

    return None


def terminar_proceso(pid: int) -> None:
    """ "Termina el proceso indicado después de iterar todos los procesos
    Actuales

    Args: nombre proceso: string
    Return: None"""
    proceso = psutil.Process(pid=pid)
    proceso.terminate()
    logging.info("Proceso con PID=%s terminado correctamente", pid)
