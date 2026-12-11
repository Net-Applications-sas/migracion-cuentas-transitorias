"""
Funciones para obtener los valores cero de un dataframe.
Objetivo: Identificar y procesar los registros que tienen un valor de importe igual a cero.
"""

from collections.abc import Generator
from enum import StrEnum
from logging import getLogger
from pathlib import Path

import pandas as pd

from app.dominio.configuracion import ConfiguracionApp
from app.libreria.utils import agregar_hojas, dinamica, leer_archivo_excel

logger = getLogger(__name__)

# Cantidad máxima de posiciones que admite un documento en el cargue estándar
MAX_POSICIONES_ESTANDAR = 999


class HojasArchivo(StrEnum):
    ESTANDAR = "valor-cero-estandar"
    MAS_POSICIONES = "valor-cero-mas999"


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

    def __init__(self, ruta_archivo: str, config: ConfiguracionApp) -> None:
        self._ruta_archivo, self._config = ruta_archivo, config
        self._df = self._obtener_dataframe()  # Lee el archivo y filtra los registros que suman 0

        # Se asignan al generar los planos
        self._tabla_posiciones = self.tabla_cantidad_posiciones()  # Atributos compuestos

    def tabla_cantidad_posiciones(self) -> pd.DataFrame:
        """Retorna la cantidad de posiciones que tiene cada documento."""
        return dinamica(
            self._df,
            filas=Columnas.DOC_COMPR,
            valores=Columnas.NO_DOCUMENTO,
            fn="count",
        )

    def generar_planos(self, procesados: list[str], rutas: tuple[Path, ...]) -> Generator[str]:
        """Genera los archivos planos de compensaciones para los registros que suman valor 0.

        Los archivos se generan en la ruta temporal; si un grupo no tiene registros,
        su archivo no se crea.
        """
        actualizar_hojas = False
        for ruta in rutas:
            if str(ruta) in procesados and ruta.exists():
                logger.info("El archivo plano de compensaciones ya fue generado: %s", ruta)
                continue

            df = self.construir_llaves(supera_posiciones=ruta == rutas[1])
            if df.empty:
                logger.warning("No se generó el dataframe de compensaciones: %s (df vacio)", ruta)
                continue

            actualizar_hojas = True
            df.to_csv(ruta, sep="\t", index=False, header=False, lineterminator="\n")
            logger.info("Archivo de compensaciones generado: %s", ruta)
            yield str(ruta)

        if actualizar_hojas:
            self._actualizar_hojas_documento_original()  # Agrega las hojas al archivo original

    def _actualizar_hojas_documento_original(self) -> None:
        agregar_hojas(
            archivo=self._ruta_archivo,
            dfs=[self._df, self.posiciones_estandar, self.posiciones_mas],
            nombres_hojas=[
                self._config.NOMBRE_HOJA_REPORTE_LIMPIO,
                HojasArchivo.ESTANDAR,
                HojasArchivo.MAS_POSICIONES,
            ],
        )

    def _obtener_valores_cero(self, df_valores: pd.DataFrame) -> list[str]:
        """Retorna los documentos cuyos importes suman valor 0.

        No modifica el dataframe recibido, ya que se puede necesitar el original.
        """
        suma = dinamica(df_valores, filas=Columnas.DOC_COMPR, valores=Columnas.IMPORTE_ML, fn="sum")
        return suma[suma[Columnas.IMPORTE_ML] == 0].index.to_list()

    def _obtener_dataframe(self) -> pd.DataFrame:
        # Leer el archivo principal con toda la informacion original
        df = leer_archivo_excel(
            self._ruta_archivo,
            self._config.NOMBRE_HOJA_REPORTE_LIMPIO,
            dtype={
                Columnas.DOC_COMPR: str,
                Columnas.LIB_MAYOR: str,
                Columnas.CENTRO_BENEFICIO: str,
            },
        )
        if isinstance(df, pd.Series):
            df = df.to_frame()

        ceros = self._obtener_valores_cero(df.loc[:, [Columnas.DOC_COMPR, Columnas.IMPORTE_ML]])
        return df[df[Columnas.DOC_COMPR].isin(ceros)]

    def construir_llaves(self, supera_posiciones: bool = False) -> pd.DataFrame:
        """Construye las columnas de la plantilla de compensaciones a partir de los registros.

        Args:
            df: registros a compensar.
            mas999: si es True, el lote se arma con el centro de beneficio en lugar del documento.

        Returns:
            DataFrame con las columnas de la plantilla, en su orden.
        """
        # No modificar el dataframe recibido (evita SettingWithCopyWarning)
        df = self._df.copy()
        df[COLUMNAS_PLANTILLA] = None
        columna_lote = Columnas.CENTRO_BENEFICIO if supera_posiciones else Columnas.DOC_COMPR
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
        return self._filtrar_por_posiciones()

    @property
    def posiciones_mas(self) -> pd.DataFrame:
        """Retorna un dataframe con los registros que tienen más de 999 posiciones"""
        return self._filtrar_por_posiciones(mas_posiciones=True)

    def _filtrar_por_posiciones(self, mas_posiciones: bool = False) -> pd.DataFrame:
        cantidad = self._tabla_posiciones[Columnas.NO_DOCUMENTO]
        mask = (
            cantidad > MAX_POSICIONES_ESTANDAR
            if mas_posiciones
            else cantidad <= MAX_POSICIONES_ESTANDAR
        )
        documentos = mask[mask].index
        return self._df[self._df[Columnas.DOC_COMPR].isin(documentos)]
