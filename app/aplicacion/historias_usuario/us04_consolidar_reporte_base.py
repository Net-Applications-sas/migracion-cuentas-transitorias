import json
from collections.abc import Callable
from enum import StrEnum
from logging import getLogger
from pathlib import Path

import pandas as pd
from typing_extensions import override

from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.interfaces.us import HistoriaUsuario
from app.libreria.excepciones import ErrorRpa
from app.libreria.utils import leer_archivo_excel

logger = getLogger(__name__)


class ColumnasInforme(StrEnum):
    DOC_COMPRAS = "Doc.compr."
    NIT = "nit"
    RAZON_SOCIAL = "razon_social"
    DENOMINACION_COMPRAS = "denominacion_compras"
    LOGISTICO_COMPRAS = "logistico_compras"
    PUNTO_RECIBO = "punto_recibo"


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
        txs = set(self._contexto_previo["descarga_informacion"]["transacciones_gestionadas"])

        df = self._insertar_columnas_adicionales(df, txs)

        transacciones: dict[str, Callable[[pd.DataFrame], pd.DataFrame]] = {
            ColumnasInforme.NIT: self._insertar_nit,
            # "razon_social": self._insertar_razon_social,
            # "denominacion_compras": self._insertar_denominacion_compras,
            # "logistico_compas": self._insertar_logistico_compas,
            # "punto_recibo": self._insertar_punto_recibo,
        }

        for transaccion in txs:
            logger.info("Insertando información TX: %s", transaccion)
            df = transacciones.get(transaccion, lambda x: x)(df)

        df.to_excel("test.xlsx", index=False)

    @property
    def ruta_reporte(self) -> Path:
        # Si la ruta del reporte se construye más de una vez; modificar este patrón
        reporte = self._contexto_previo["depuracion"]["ruta"]
        return Path(reporte)

    # Metodos privados para construcción del informe base
    def _insertar_nit(self, df: pd.DataFrame) -> pd.DataFrame:
        documentos = df[ColumnasInforme.DOC_COMPRAS].dropna().unique().astype(str).tolist()
        documentos = ",".join(f"'{doc}'" for doc in documentos)

        query = f"""SELECT documento_compras, nit, organizacion_compras 
        FROM {self._esquema}.nit 
        WHERE documento_compras IN ({documentos})"""

        resultado = self._db.seleccionar(consulta=query)
        lookup = {fila[0]: fila[1] for fila in resultado or []}
        df[ColumnasInforme.NIT] = df[ColumnasInforme.DOC_COMPRAS].astype(str).map(lookup)
        return df

    def _insertar_razon_social(self, df: pd.DataFrame) -> pd.DataFrame:
        return df

    def _insertar_denominacion_compras(self, df: pd.DataFrame) -> pd.DataFrame:
        return df

    def _insertar_logistico_compas(self, df: pd.DataFrame) -> pd.DataFrame:
        return df

    def _insertar_punto_recibo(self, df: pd.DataFrame) -> pd.DataFrame:
        return df

    def _obtener_id_ticket(self) -> int:
        ctx_ejecucion = self._contexto_app.ctx_ejecucion
        if ctx_ejecucion is None:
            raise ValueError("El contexto de ejecución no puede ser None.")

        return ctx_ejecucion.id_ticket

    def _obtener_contexto_previo(self) -> dict:
        contexto: str | None = self._utilsdb.obtener_contexto_hu(self.HU_PREVIA, self._id_ticket)
        return json.loads(contexto or "{}")

    def _insertar_columnas_adicionales(
        self, df: pd.DataFrame, transacciones: set, valores: list | None = None
    ) -> pd.DataFrame:
        if not transacciones:
            logger.warning("No se encontraron transacciones gestionadas en el contexto previo")
            raise ErrorRpa("No se encontraron transacciones gestionadas en el contexto previo")

        for columna in self._transacciones_activas:
            if columna["nombre"] in df.columns and columna["nombre"] not in transacciones:
                continue
            df.insert(columna["indice"], columna["nombre"], valores)

        return df.copy()


# Crea codigo para pora hacer ejecucion unitaria
if __name__ == "__main__":
    # todo: eliminar al pasar a producción. Solo para pruebas locales
    from app.aplicacion.arranque import ArranqueBot
    from app.dominio.entidades.contexto import ContextoEjecucion

    contexto_app = ArranqueBot.arranque()
    contexto_app.ctx_ejecucion = ContextoEjecucion([ConsolidarReporteBase.codigo_hu], id_ticket=15)
    ConsolidarReporteBase(contexto_app).ejecutar()
