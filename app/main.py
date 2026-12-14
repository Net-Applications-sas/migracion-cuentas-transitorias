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
from app.aplicacion.historias_usuario.us04_consolidar_reporte_base import ConsolidarReporteBaseUS04
from app.aplicacion.historias_usuario.us05_reporte_extemporaneo import ReporteExtemporaneoUS05
from app.aplicacion.historias_usuario.us06_compensaciones_valor_cero import (
    CompensacionesValorCeroUS06,
)
from app.aplicacion.historias_usuario.us07_compensaciones_parciales import (
    CompensacionesParcialesUS07,
)
from app.aplicacion.tuberia import Tuberia
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.interfaces.us import HistoriaUsuario


def principal() -> int:
    """Punto de entrada principal de la aplicación: arranca el bot, construye
    las historias de usuario y las ejecuta a través de la Tuberia.

    Returns:
        int: código de salida del proceso (0 éxito, 1 error).
    """
    ctx: ContextoApp = ArranqueBot.arranque()
    try:
        # Historias de usuario encargadas de generar las conciliaciones y reportes finales
        compensaciones: list[HistoriaUsuario] = [
            CompensacionesValorCeroUS06(ctx_app=ctx),
            CompensacionesParcialesUS07(ctx_app=ctx),
        ]

        historias_usuario: list[HistoriaUsuario] = [
            DespliegueAmbienteUS00(config=ctx.configuracion, db=ctx.basedatos, ctx=ctx),
            CargueInsumosDBUS01(ctx=ctx, config=ctx.configuracion, db=ctx.basedatos),
            *crear_reporteria(ctx=ctx),
            *compensaciones,  # Lista de historias de usuario encargadas de generar compensaciones
            ReporteExtemporaneoUS05(ctx, crear_reporteria(ctx, informe_extemporaneo=True)),
        ]
        tuberia = Tuberia(hus_ejecutar=historias_usuario, ctx_app=ctx)
        return tuberia.ejecutar()  # Punto de partida para la ejecución | PIPELINE inicial
    finally:
        # El ciclo de vida de la conexión a BD vive mientras viva la aplicación
        ctx.basedatos.cerrar()


def crear_reporteria(ctx: ContextoApp, informe_extemporaneo: bool = False) -> list[HistoriaUsuario]:
    """Crea la lista de historias de usuario encargadas de generar los reportes.

    Args:
        ctx (ContextoApp): contexto de la aplicación con configuración y dependencias.
        informe_extemporaneo (bool): indica si las historias se construyen para
            la ejecución del reporte extemporáneo (por defecto False).

    Returns:
        list[HistoriaUsuario]: historias US02, US03 y US04 listas para ejecutar.
    """
    return [
        ProgramacionReporteSapUS02(contexto_app=ctx, informe_extemporaneo=informe_extemporaneo),
        GenerarInformeBaseUS03(contexto_app=ctx, informe_extemporaneo=informe_extemporaneo),
        ConsolidarReporteBaseUS04(contexto_app=ctx, informe_extemporaneo=informe_extemporaneo),
    ]


if __name__ == "__main__":
    sys.exit(principal())
