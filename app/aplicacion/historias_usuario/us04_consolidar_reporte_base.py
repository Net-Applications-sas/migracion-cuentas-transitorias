import json
import re
from collections.abc import Callable
from enum import StrEnum
from logging import getLogger
from pathlib import Path

import pandas as pd
from typing_extensions import override

from app.aplicacion.funciones.insertar_columnas import ColumnasInforme, InsertarColumnas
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
    HU_PREVIA = "HU03"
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
        self._transacciones_activas = json.loads(self._config.TRANSACCIONES_ACTIVAS)
        if not self._contexto_previo:
            logger.warning("No se encontró contexto previo para la HU03")
            raise ErrorRpa("No se encontro contexto previo para la HU03")

        df = leer_archivo_excel(str(self.ruta_reporte), self._config.NOMBRE_HOJA_REPORTE_LIMPIO)
        assert isinstance(df, pd.DataFrame)  # Asegurarse que el df es tipo DataFrame
        txs = list(
            dict.fromkeys(
                self._contexto_previo["descarga_informacion"]["transacciones_gestionadas"]
            )
        )

        df = self._insertar_columnas_adicionales(df, txs)
        insertar_columnas = InsertarColumnas(self._db, self._esquema)

        transacciones: dict[str, Callable[[pd.DataFrame], pd.DataFrame]] = {
            ColumnasInforme.NIT: insertar_columnas.insertar_nit,
            ColumnasInforme.RAZON_SOCIAL: insertar_columnas.insertar_razon_social,
            # ColumnasInforme.DENOMINACION_COMPRAS: self._insertar_denominacion_compras,
            ColumnasInforme.LOG_COMPRAS: insertar_columnas.insertar_logistico_compas,
            # ColumnasInforme.PUNTO_RECIBO: self._insertar_punto_recibo,
        }

        for transaccion in txs:
            logger.info("Insertando información TX: %s", transaccion)
            df = transacciones.get(transaccion, lambda x: x)(df)

        for columna in ColFechas:
            if columna not in df.columns:
                logger.warning("La columna %s no existe en el DataFrame", columna)
                raise ErrorRpa(f"La columna {columna} no existe en el DataFrame")

            df = self._desglozar_columnas(df, columna)

        # df.to_excel("test.xlsx", index=False)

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
        contexto: str | None = self._utilsdb.obtener_contexto_hu(self.HU_PREVIA, self._id_ticket)
        return json.loads(contexto or "{}")

    def _insertar_columnas_adicionales(
        self, df: pd.DataFrame, transacciones: list, valores: list | None = None
    ) -> pd.DataFrame:
        if not transacciones:
            logger.warning("No se encontraron transacciones gestionadas en el contexto previo")
            raise ErrorRpa("No se encontraron transacciones gestionadas en el contexto previo")

        for columna in self._transacciones_activas:
            if columna["nombre"] in df.columns and columna["nombre"] not in transacciones:
                continue
            df.insert(columna["indice"], columna["nombre"], valores)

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
    contexto_app.ctx_ejecucion = ContextoEjecucion([ConsolidarReporteBase.codigo_hu], id_ticket=15)
    ConsolidarReporteBase(contexto_app).ejecutar()
