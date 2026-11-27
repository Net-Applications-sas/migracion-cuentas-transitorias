"""
Historia de usuario encargada de generar las compensaciones de los registros que suman un valor 0.
Extiende de la interfaz Historia de Usuario para poder heredar acciones y su respectiva ejecución.
"""

import json
from datetime import datetime
from enum import StrEnum
from logging import getLogger
from pathlib import Path

import pandas as pd

from app.aplicacion.funciones.cargar_compensaciones_sap import CargarCompensacionesSAP
from app.aplicacion.funciones.obtener_sesion_sap import obtener_sesion_sap
from app.aplicacion.funciones.obtener_valores_cero import Columnas, ValoresCero
from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.interfaces.us import HistoriaUsuario
from app.libreria.reintentos import reintentar
from app.libreria.utils import agregar_hojas, dinamica, leer_archivo_excel, obtener_id_ticket

logger = getLogger(__name__)


# Historia de usuario que genera el archivo depurado (transitoria) usado como insumo
CODIGO_HU_DEPURACION = "HU03"


class HojasArchivo(StrEnum):
    ESTANDAR = "valor-cero-estandar"
    MAS_POSICIONES = "valor-cero-mas999"


class CompensacionesValorCeroUS06(HistoriaUsuario):
    codigo_hu = "HU06"

    def __init__(self, ctx_app: ContextoApp) -> None:
        self._db, self._config = ctx_app.basedatos, ctx_app.configuracion
        self._esquema = ctx_app.configuracion.root.base_datos.esquema
        self._utilsb = UtilidadesDB(self._config, self._db)
        self._id_ticket = obtener_id_ticket(ctx_app)

    def ejecutar(self) -> None:
        contexto_previo = self._utilsb.obtener_contexto_hu(CODIGO_HU_DEPURACION, self._id_ticket)
        contexto_local = self._utilsb.obtener_contexto_hu(self.codigo_hu, self._id_ticket)
        dic_contexto_previo = json.loads(contexto_previo or "{}")
        dic_contexto_local = json.loads(contexto_local or "{}")

        ruta = dic_contexto_previo.get("depuracion", {}).get("ruta", "")

        # Se valida `ruta` explícitamente: Path("") apunta al directorio actual y siempre existe
        if not ruta or not Path(ruta).exists():
            raise ValueError("No se encontró el archivo transitoria para generar compensaciones")

        # Leer el archivo principal con toda la informacion original
        df = leer_archivo_excel(
            ruta,
            self._config.NOMBRE_HOJA_REPORTE_LIMPIO,
            dtype={
                Columnas.DOC_COMPR: str,
                Columnas.LIB_MAYOR: str,
                Columnas.CENTRO_BENEFICIO: str,
            },
        )
        if isinstance(df, pd.Series):
            df = df.to_frame()

        documentos_cero = self._obtener_valores_cero(
            df.loc[:, [Columnas.DOC_COMPR, Columnas.IMPORTE_ML]]
        )
        ceros = ValoresCero(
            df=df[df[Columnas.DOC_COMPR].isin(documentos_cero)],
            config=self._config,
        )
        ceros.generar_planos()  # Genera los archivos planos de compensaciones para los registros
        agregar_hojas(
            archivo=ruta,
            dfs=[df, ceros.posiciones_estandar, ceros.posiciones_mas999],
            nombres_hojas=[
                self._config.NOMBRE_HOJA_REPORTE_LIMPIO,
                HojasArchivo.ESTANDAR,
                HojasArchivo.MAS_POSICIONES,
            ],
        )
        # Actividades principales: realizar compensaciones
        self._orquestar_compensaciones(ceros, dic_contexto_local)

    def _orquestar_compensaciones(self, valores_cero: ValoresCero, contexto: dict) -> None:
        # Se define fuera del intento para que un reintento no vuelva a cargar en SAP
        # los archivos que ya se procesaron en el intento anterior.
        # Las rutas se guardan como texto para poder compararlas y serializarlas en el contexto.
        procesados: list[str] = contexto.get("procesados", [])

        @reintentar(veces=self._config.CANTIDAD_INTENTOS, segundos_espera=self._config.DELAY_BAJO)
        def _intento() -> list[str]:
            for ruta in (valores_cero.ruta_estandar, valores_cero.ruta_mas999):
                if ruta is None or not ruta.exists():
                    logger.warning("No se encontró el archivo de compensaciones: %s", ruta)
                    continue

                if str(ruta) in procesados:
                    logger.info("El archivo de compensaciones ya fue procesado: %s", ruta)
                    continue

                self._realizar_cargue_compensaciones_sap(ruta)
                procesados.append(str(ruta))

            return procesados

        try:
            procesados = _intento()  # Se realiza el cargue de compensaciones en SAP
            logger.info("Se han procesado los archivos: %s", procesados)
            logger.info("Actualizando el contexto de la historia de usuario %s", self.codigo_hu)

            nuevo_contexto = {"procesados": procesados}  # Se actualiza el nuevo contexto procesado
            self._utilsb.actualizar_contexto_hu(self.codigo_hu, self._id_ticket, nuevo_contexto)
            logger.info("Se ha actualizado el contexto de historia de usuario %s", self.codigo_hu)
        except Exception as exc:
            logger.error("Error al realizar el cargue de compensaciones en SAP: %s", exc)
            raise

    def _realizar_cargue_compensaciones_sap(self, archivo_plano: Path) -> None:
        sap_interaccion = obtener_sesion_sap(
            config=self._config,
            conexion=self._config.root.sap.conexion_corporativo,
            contrasena=self._config.root.sap.contrasena_corporativo,
        )
        cargar_compensaciones = CargarCompensacionesSAP(sap=sap_interaccion)
        # Metódo principal que se encarga de realizar el cargue y compensa dentro de SAP
        cargar_compensaciones.cargar_compensacion(ruta=str(archivo_plano))

    def _obtener_valores_cero(self, df_valores: pd.DataFrame) -> list[str]:
        """Retorna los documentos cuyos importes suman valor 0.

        No modifica el dataframe recibido, ya que se puede necesitar el original.
        """
        suma = dinamica(df_valores, filas=Columnas.DOC_COMPR, valores=Columnas.IMPORTE_ML, fn="sum")
        return suma[suma[Columnas.IMPORTE_ML] == 0].index.to_list()


# Genera el código para realizar una ejecución unitaria
if __name__ == "__main__":
    # todo: eliminar al pasar a producción. Solo para pruebas locales
    from app.aplicacion.arranque import ArranqueBot
    from app.dominio.entidades.contexto import ContextoEjecucion, ParametrosReporte, TipoReporte

    contexto_app = ArranqueBot.arranque()
    contexto_app.ctx_ejecucion = ContextoEjecucion(
        [CompensacionesValorCeroUS06.codigo_hu],
        id_ticket=1114,
        parametros_reporte=ParametrosReporte(
            tipo=TipoReporte.BASE,
            fecha=datetime.now(),
            generar_extemporaneo=False,
            fecha_extemporaneo=None,
        ),
    )
    CompensacionesValorCeroUS06(contexto_app).ejecutar()
