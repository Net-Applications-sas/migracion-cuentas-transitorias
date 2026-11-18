"""Decorador de reintento para interacciones inestables con GUI.

Convierte en explícita, visible en código y testeable la configuración
implícita de "reintentar en error" de AA, en lugar de una casilla
oculta en las propiedades de una acción grabada."""

import functools
import logging
import time
from collections.abc import Callable
from typing import TypeVar

logger = logging.getLogger(__name__)
T = TypeVar("T")


def reintentar(veces: int = 3, segundos_espera: float = 2.0, excepciones: tuple = (Exception,)):
    """Reintenta la función decorada hasta `veces` intentos, esperando
    `segundos_espera` entre cada uno, capturando solo las `excepciones` indicadas.

    Args:
        veces (int): número máximo de intentos de ejecución (por defecto 3).
        segundos_espera (float): segundos de espera entre cada intento (por defecto 2.0).
        excepciones (tuple): excepciones que se capturan para reintentar
            (por defecto (Exception,)).

    Returns:
        Callable: decorador que envuelve la función con la política de reintentos.
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> T:
            ultima_exc: Exception | None = None
            for intento in range(1, veces + 1):
                logger.info("Intento %s/%s para %s", intento, veces, func.__name__)
                try:
                    return func(*args, **kwargs)
                except excepciones as exc:
                    ultima_exc = exc
                    logger.warning(
                        "Intento %s/%s falló para %s: %s", intento, veces, func.__name__, exc
                    )
                    if intento < veces:
                        time.sleep(segundos_espera)
            # Necesario para no tener error si se llega a lanzar None
            if ultima_exc is None:
                raise ValueError("El valor de la ultima ejecución no puede ser None")
            raise ultima_exc

        return wrapper

    return decorator
