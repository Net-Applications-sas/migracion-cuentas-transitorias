"""
Funciones para obtener los valores cero de un dataframe.
Objetivo: Identificar y procesar los registros que tienen un valor de importe igual a cero.
"""

from datetime import datetime
from enum import StrEnum
from logging import getLogger
from pathlib import Path

import pandas as pd

from app.dominio.configuracion import ConfiguracionApp
from app.libreria.utils import dinamica

logger = getLogger(__name__)

# Cantidad máxima de posiciones que admite un documento en el cargue estándar
MAX_POSICIONES_ESTANDAR = 999


class Plantilla(StrEnum):
    NUMERO_LOTE = "NUMERO DE LOTE"
    ID_PROCESO = "ID PROCESO"
    NO_DOCUMENTO = "No. DOCUMENTO"
    CUENTA1 = "CUENTA1"
    EJERCICIO = "EJERCICIO"
    NUMERO_APUNTE_CONTABLE = "NUMERO APUNTE CONTABLE"
    NO_DEUDOR = "N. DEUDOR"
    NO_ACREDOR = "N. ACREDOR"
    CUENTA = "CUENTA"
    CLASE_DOCUMENTO = "CLASE DOCUMENTO"
    FECHA_DOCUMENTO = "FECHA DOCUMENTO"
    FECHA_CONTABILIDAD = "FECHA CONTABILIDAD"
    MONEDA = "MONEDA"


# Columnas del archivo plano, en el orden que define la plantilla
COLUMNAS_PLANTILLA = [col.value for col in Plantilla]


class Columnas(StrEnum):
    DOC_COMPR = "Doc.compr."
    IMPORTE_ML = "Importe en ML"
    LOTE = "LOTE"
    LIB_MAYOR = "Lib.mayor"
    CENTRO_BENEFICIO = "CeBe"
    NO_DOCUMENTO = "Nº doc."
    ANO = "Año"
    ITEM = "ITEM"


class ValoresCero:
    """Agrupa los registros que suman valor 0 y genera sus archivos planos de compensación."""

    def __init__(self, df: pd.DataFrame, config: ConfiguracionApp) -> None:
        self._df, self._config = df, config

        # Generadas por constructor
        self._ruta_temporales = Path(config.FOLDER_LOCAL) / config.RUTA_TEMPORALES
        self._marca_temporal = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Se asignan al generar los planos
        self.ruta_estandar: Path | None = None
        self.ruta_mas999: Path | None = None

        # Atributos compuestos
        self._tabla_posiciones = self.tabla_cantidad_posiciones()

    def tabla_cantidad_posiciones(self) -> pd.DataFrame:
        """Retorna la cantidad de posiciones que tiene cada documento."""
        return dinamica(
            self._df, filas=Columnas.DOC_COMPR, valores=Columnas.NO_DOCUMENTO, fn="count"
        )

    def generar_planos(self) -> None:
        """Genera los archivos planos de compensaciones para los registros que suman valor 0.

        Los archivos se generan en la ruta temporal; si un grupo no tiene registros,
        su archivo no se crea.
        """
        self.ruta_estandar = self._ruta_temporales / f"compensaciones_{self._marca_temporal}.txt"
        self.ruta_mas999 = self._ruta_temporales / f"compensaciones_mas_{self._marca_temporal}.txt"

        planos = (
            (self.construir_llaves(self.posiciones_estandar), self.ruta_estandar),
            (self.construir_llaves(self.posiciones_mas999, mas999=True), self.ruta_mas999),
        )
        for df, ruta in planos:
            if df.empty:
                logger.warning("No se generó el archivo de compensaciones: %s (df vacio)", ruta)
                continue

            df.to_csv(ruta, sep="\t", index=False, header=False, lineterminator="\n")
            logger.info("Archivo de compensaciones generado: %s", ruta)

    def construir_llaves(self, df: pd.DataFrame, mas999: bool = False) -> pd.DataFrame:
        """Construye las columnas de la plantilla de compensaciones a partir de los registros.

        Args:
            df: registros a compensar.
            mas999: si es True, el lote se arma con el centro de beneficio en lugar del documento.

        Returns:
            DataFrame con las columnas de la plantilla, en su orden.
        """
        df = df.copy()  # No modificar el dataframe recibido (evita SettingWithCopyWarning)
        df[COLUMNAS_PLANTILLA] = None

        columna_lote = Columnas.CENTRO_BENEFICIO if mas999 else Columnas.DOC_COMPR

        df[Plantilla.NUMERO_LOTE] = df[Columnas.LIB_MAYOR] + df[columna_lote]
        df[Plantilla.ID_PROCESO] = self._config.ID_PROCESO
        df[Plantilla.NO_DOCUMENTO] = df[Columnas.NO_DOCUMENTO]
        df[Plantilla.EJERCICIO] = df[Columnas.ANO]
        df[Plantilla.NUMERO_APUNTE_CONTABLE] = df[Columnas.ITEM]
        df[Plantilla.CUENTA] = self._config.NUMERO_CUENTA
        df[Plantilla.MONEDA] = self._config.MONEDA_PLANTILLA

        return df[COLUMNAS_PLANTILLA]

    @property
    def posiciones_estandar(self) -> pd.DataFrame:
        """Retorna un dataframe con los registros que tienen 999 o menos posiciones"""
        return self._filtrar_por_posiciones(mas999=False)

    @property
    def posiciones_mas999(self) -> pd.DataFrame:
        """Retorna un dataframe con los registros que tienen más de 999 posiciones"""
        return self._filtrar_por_posiciones(mas999=True)

    def _filtrar_por_posiciones(self, mas999: bool) -> pd.DataFrame:
        cantidad = self._tabla_posiciones[Columnas.NO_DOCUMENTO]
        mask = cantidad > MAX_POSICIONES_ESTANDAR if mas999 else cantidad <= MAX_POSICIONES_ESTANDAR
        documentos = mask[mask].index
        return self._df[self._df[Columnas.DOC_COMPR].isin(documentos)]
