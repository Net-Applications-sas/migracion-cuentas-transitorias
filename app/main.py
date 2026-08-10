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

from app.aplicacion.arranque import ArranqueBot
from app.aplicacion.historias_usuario.us00_despliegue_ambiente import DespliegueAmbienteUS00
from app.aplicacion.historias_usuario.us01_cargue_insumos_db import CargueInsumosDBUS01
from app.aplicacion.historias_usuario.us02_programacion_reporte_sap import (
    ProgramacionReporteSapUS02,
)
from app.aplicacion.tuberia import Tuberia
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario


def principal() -> int:
    ctx: ContextoApp = ArranqueBot.arranque()

    historias_usuario: list[HistoriaUsuario] = [
        DespliegueAmbienteUS00(config=ctx.configuracion, db=ctx.basedatos, ctx=ctx),
        CargueInsumosDBUS01(config=ctx.configuracion, db=ctx.basedatos),
        ProgramacionReporteSapUS02(
            config=ctx.configuracion,
            id_ticket=ctx.ctx_ejecucion.id_ticket if ctx.ctx_ejecucion else 0,
        ),
    ]

    tuberia = Tuberia(hus_ejecutar=historias_usuario, ctx_app=ctx)
    return tuberia.ejecutar()  # Punto de partida para la ejecución | PIPELINE inicial


if __name__ == "__main__":
    sys.exit(principal())
