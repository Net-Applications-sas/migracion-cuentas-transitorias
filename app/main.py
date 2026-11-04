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
from app.aplicacion.historias_usuario.us00_desplegar_ambiente import DespliegueAmbienteUS00
from app.aplicacion.historias_usuario.us01_cargar_insumos_basedatos import CargueInsumosDBUS01
from app.aplicacion.historias_usuario.us02_generar_reporte_transitoria import (
    ProgramacionReporteSapUS02,
)
from app.aplicacion.historias_usuario.us03_crear_informe_base import GenerarInformeBaseUS03
from app.aplicacion.historias_usuario.us04_consolidar_reporte_base import ConsolidarReporteBase
from app.aplicacion.tuberia import Tuberia
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.interfaces.us import HistoriaUsuario


def principal() -> int:
    ctx: ContextoApp = ArranqueBot.arranque()
    # Historias de usuario encargadas de generar los diferentes reportes
    reporteria: list[HistoriaUsuario] = [
        ProgramacionReporteSapUS02(contexto_app=ctx),
        GenerarInformeBaseUS03(contexto_app=ctx),
        ConsolidarReporteBase(contexto_app=ctx),
    ]
    # Historias de usuario encargadas de generar las conciliaciones y reportes finales
    conciliaciones: list[HistoriaUsuario] = []

    historias_usuario: list[HistoriaUsuario] = [
        DespliegueAmbienteUS00(config=ctx.configuracion, db=ctx.basedatos, ctx=ctx),
        CargueInsumosDBUS01(config=ctx.configuracion, db=ctx.basedatos),
        *reporteria,
        *conciliaciones,
    ]
    tuberia = Tuberia(hus_ejecutar=historias_usuario, ctx_app=ctx)
    return tuberia.ejecutar()  # Punto de partida para la ejecución | PIPELINE inicial


if __name__ == "__main__":
    sys.exit(principal())
