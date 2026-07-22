"""Este archivo contiene el punto de entrada de cada tarea y actividad
se desarrolla con el fin de poder orquestar las actividades de cada una
de las historias de usuario

Este punto de entrada tiene únicamente las siguientes responsabilidades
- Cargar la configuración
- Configurar el sistema de logging
- Garantizar las dependencias necesarias para la ejecución
- Manejo de errores durante toda la aplicación
- Notificaciones de error, información y finalización de proceso
"""

import sys

from app.aplicacion.arranque import arranque
from app.aplicacion.historias_usuario.us00_despliegue_ambiente import (
    DespliegueAmbienteUS,
)
from app.aplicacion.historias_usuario.us01_cargue_insumos_db import CargueInsumosDBUS
from app.aplicacion.tuberia import Tuberia
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario


def principal() -> int:
    contexto = arranque()

    historias_usuario: list[HistoriaUsuario] = [
        DespliegueAmbienteUS(contexto.config, contexto.configuracion_raiz),
        CargueInsumosDBUS(
            contexto.config, contexto.configuracion_raiz, contexto.base_datos
        ),
        # TODO: agregar más historias de usuario
    ]
    tuberia = Tuberia(
        historias_usuario=historias_usuario,
        notificador=contexto.notificador,
        config=contexto.config,
        config_raiz=contexto.configuracion_raiz,
    )
    return tuberia.ejecutar()


if __name__ == "__main__":
    sys.exit(principal())
