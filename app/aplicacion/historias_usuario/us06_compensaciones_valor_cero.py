"""
Historia de usuario encargada de genera las compensaciones de los registros que suman un valor 0.
Extiende de la interfaz Historia de Usuario para poder heredar acciones y su respectiva ejecución.
"""

import json
from datetime import datetime

from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.contexto import ContextoApp, ParametrosReporte, TipoReporte
from app.dominio.puertos.interfaces.us import HistoriaUsuario
from app.libreria.utils import leer_archivo_excel, obtener_id_ticket


class CompensacionesValorCeroUS06(HistoriaUsuario):
    codigo_hu = "HU06"

    def __init__(self, ctx_app: ContextoApp) -> None:
        self._db, self._config = ctx_app.basedatos, ctx_app.configuracion
        self._esquema = ctx_app.configuracion.root.base_datos.esquema
        self._utilsb = UtilidadesDB(self._config, self._db)
        self._id_ticket = obtener_id_ticket(ctx_app)

    def ejecutar(self) -> None:
        contexto_hu = self._utilsb.obtener_contexto_hu("HU03", self._id_ticket)
        ruta_transitoria = json.loads(contexto_hu or "{}")["depuracion"]["ruta"]

        if not ruta_transitoria:
            raise ValueError("No se encontró el archivo transitoria para generar compensaciones")

        # todo: validar las columnas que requieren ser cargadas en el df
        df = leer_archivo_excel(ruta_transitoria, self._config.NOMBRE_HOJA_REPORTE_LIMPIO)


# Genera el código para realizar una ejecución unitaria
if __name__ == "__main__":
    # todo: eliminar al pasar a producción. Solo para pruebas locales
    from app.aplicacion.arranque import ArranqueBot
    from app.dominio.entidades.contexto import ContextoEjecucion

    contexto_app = ArranqueBot.arranque()
    contexto_app.ctx_ejecucion = ContextoEjecucion(
        [CompensacionesValorCeroUS06.codigo_hu],
        id_ticket=1110,
        parametros_reporte=ParametrosReporte(
            tipo=TipoReporte.BASE,
            fecha=datetime.now(),
            generar_extemporaneo=False,
            fecha_extemporaneo=None,
        ),
    )
    CompensacionesValorCeroUS06(contexto_app).ejecutar()
