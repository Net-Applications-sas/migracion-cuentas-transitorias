import json
import re
from collections.abc import Callable
from enum import StrEnum
from logging import getLogger
from pathlib import Path

import pandas as pd
from typing_extensions import override

from app.aplicacion.funciones.insertar_informacion import Columnas, InsertarDatosEnColumnas
from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.interfaces.us import HistoriaUsuario
from app.libreria.excepciones import ErrorRpa
from app.libreria.utils import leer_archivo_excel

logger = getLogger(__name__)


class ColFechas(StrEnum):
    FECHA_CONTABILIDAD = "Fe.contab."
    FECHA_VALOR = "Fecha valor"


class ConsolidarReporteBase(HistoriaUsuario):
    codigo_hu = "HU04"

    def __init__(self, contexto_app: ContextoApp) -> None:
        self._contexto_app = contexto_app
        self._config = contexto_app.configuracion
        self._db = contexto_app.basedatos
        self._esquema = contexto_app.configuracion.root.base_datos.esquema
        self._utilsdb = UtilidadesDB(self._config, self._db)

    @override
    def ejecutar(self) -> None:
        self._id_ticket = self._obtener_id_ticket()
        self._contexto_previo = self._obtener_contexto_previo()
        if not self._contexto_previo:
            logger.warning("No se encontró contexto previo para la HU03")
            raise ErrorRpa("No se encontro contexto previo para la HU03")

        df = leer_archivo_excel(str(self.ruta_reporte), self._config.NOMBRE_HOJA_REPORTE_LIMPIO)
        assert isinstance(df, pd.DataFrame)  # Asegurarse que el df es tipo DataFrame
        transacciones_activas: list[dict] = json.loads(self._config.TRANSACCIONES_ACTIVAS)
        columnas_adicionales: list[dict] = json.loads(self._config.COLUMNAS_ADICIONALES_REPORTE)
        columnas = [*transacciones_activas, *columnas_adicionales]

        df = self._insertar_columnas_adicionales(df, columnas)
        insertar_info = InsertarDatosEnColumnas(self._config, self._db, self._esquema)

        # Es necesario mantener un orden de ejecución para las transacciones
        metodos_insertar: list[tuple[Columnas, Callable[[pd.DataFrame], pd.DataFrame]]] = [
            (Columnas.NIT, insertar_info.insertar_nit),
            (Columnas.RAZON_SOCIAL, insertar_info.insertar_razon_social),
            (Columnas.ORGANIZACION_COMPRAS, insertar_info.insertar_organizacion_compras),
            (Columnas.DENOMINACION_COMPRAS, insertar_info.insertar_denominacion_compras),
            (Columnas.LOG_COMPRAS, insertar_info.insertar_logistico_compas),
            (Columnas.PUNTO_RECIBO, insertar_info.insertar_punto_recibo),
            (Columnas.PROPIAS_TRANSVERSALES, insertar_info.insertar_propmulti),
            (Columnas.UNIDAD_DETALLADA, insertar_info.insertar_unidad_detallada),
            (Columnas.SUB_DIVISION, insertar_info.insertar_sub_division),
            (Columnas.NOMBRE_NEGOCIO, insertar_info.insertar_nombre_negocio),
        ]

        for transaccion in metodos_insertar:
            logger.info("Insertando información TX: %s", transaccion[0])  # [0] nombre transacción
            df = transaccion[1](df)  # [1] método ejecución transacción

        for columna in ColFechas:
            if columna not in df.columns:
                logger.warning("La columna %s no existe en el DataFrame", columna)
                raise ErrorRpa(f"La columna {columna} no existe en el DataFrame")

            df = self._desglozar_columnas(df, columna)

        df.to_excel("test.xlsx", index=False)

    @property
    def ruta_reporte(self) -> Path:
        # Si la ruta del reporte se construye más de una vez; modificar este patrón
        reporte = self._contexto_previo["depuracion"]["ruta"]
        return Path(reporte)

    # Metodos privados para construcción del informe base
    def _obtener_id_ticket(self) -> int:
        ctx_ejecucion = self._contexto_app.ctx_ejecucion
        if ctx_ejecucion is None:
            raise ValueError("El contexto de ejecución no puede ser None.")

        return ctx_ejecucion.id_ticket

    def _obtener_contexto_previo(self) -> dict:
        contexto: str | None = self._utilsdb.obtener_contexto_hu("HU03", self._id_ticket)
        return json.loads(contexto or "{}")

    def _insertar_columnas_adicionales(
        self, df: pd.DataFrame, transacciones: list[dict], valores: list | None = None
    ) -> pd.DataFrame:
        if not transacciones:
            logger.warning("No se encontraron transacciones gestionadas en el contexto previo")
            raise ErrorRpa("No se encontraron transacciones gestionadas en el contexto previo")

        for columna in sorted(transacciones, key=lambda x: x["indice"]):
            nombre, indice = columna["nombre"], columna["indice"]
            if nombre in df.columns:
                logger.info("La columna %s ya existe en el DF, se omite su inserción", nombre)
                continue
            df.insert(indice, nombre, valores)
            logger.info("Columna %s insertada en la posición %d", nombre, indice)

        return df.copy()

    def _desglozar_columnas(self, df: pd.DataFrame, columna: str) -> pd.DataFrame:
        mapper = {1: "DIA", 2: "MES", 3: "AÑO"}
        nombre = re.sub("[^a-zA-Z0-9]", "", columna)  # Elimina caracteres especiales
        df_desglosado = df[columna].str.split(".", expand=True)
        df_desglosado.columns = [f"{nombre}_{mapper[i + 1]}" for i in range(df_desglosado.shape[1])]
        posicion = df.columns.get_loc(columna)
        posicion = posicion + 1 if isinstance(posicion, int) else -1

        for nombre_columna in reversed(df_desglosado.columns):
            df.insert(posicion, nombre_columna, df_desglosado[nombre_columna])

        return df.copy()


# Crea codigo para pora hacer ejecucion unitaria
if __name__ == "__main__":
    # todo: eliminar al pasar a producción. Solo para pruebas locales
    from app.aplicacion.arranque import ArranqueBot
    from app.dominio.entidades.contexto import ContextoEjecucion

    contexto_app = ArranqueBot.arranque()
    contexto_app.ctx_ejecucion = ContextoEjecucion([ConsolidarReporteBase.codigo_hu], id_ticket=16)
    ConsolidarReporteBase(contexto_app).ejecutar()
