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
from app.dominio.services.fechas_reporte import es_ultimo_dia_mes
from app.libreria.excepciones import ErrorRpa
from app.libreria.utils import agregar_hojas, dinamica, leer_archivo_excel

logger = getLogger(__name__)

# Cantidad máxima de posiciones que admite un documento en el cargue estándar
MAX_POSICIONES_ESTANDAR = 999
NOMBRE_HOJA_VALORES_CERO = "valores-cero"
NUMERO_LOTE = "NUMERO DE LOTE"


class Plantilla(StrEnum):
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

    def generar_planos(self, ruta: Path) -> None:
        """Genera los archivos planos de compensaciones para los registros que suman valor 0.

        Los archivos se generan en la ruta temporal; si un grupo no tiene registros,
        su archivo no se crea.
        """
        df_original = self.dataframe(self._ruta_archivo, self._config.NOMBRE_HOJA_REPORTE_LIMPIO)
        valores_cero = self.get_dataframe_valores_cero(df_original)  # Atributos compuestos
        valores_cero_llaves = self.construir_lotes(df=valores_cero)

        if valores_cero_llaves.empty:
            msg = f"No se generó el dataframe de compensaciones: {ruta} (df vacio)"
            logger.warning(msg)
            raise ErrorRpa(msg)

        plantilla = self.aplicar_plantila(df=valores_cero_llaves)
        plantilla.to_csv(ruta, sep="\t", index=False, header=False, lineterminator="\n")

        # Actualizar las hojas del archivo original con los registros originales y los que suman 0
        agregar_hojas(
            archivo=self._ruta_archivo,
            dfs=[df_original, valores_cero_llaves],
            nombres_hojas=[
                self._config.NOMBRE_HOJA_REPORTE_LIMPIO,
                NOMBRE_HOJA_VALORES_CERO,
            ],
        )
        logger.info("Archivo compensaciones generado correctamente en la siguiente ruta: %s", ruta)

    @staticmethod
    def dataframe(ruta: str, hoja: str) -> pd.DataFrame:
        # Leer el archivo principal con toda la informacion original
        df = leer_archivo_excel(
            ruta,
            hoja,
            dtype={
                Columnas.DOC_COMPR: str,
                Columnas.LIB_MAYOR: str,
                Columnas.CENTRO_BENEFICIO: str,
            },
        )
        if isinstance(df, pd.Series):
            df = df.to_frame()

        return df  # Retorna el dataframe original con toda la información

    @staticmethod
    def get_dataframe_valores_cero(df: pd.DataFrame) -> pd.DataFrame:
        """Retorna un dataframe con los registros que suman valor 0."""
        ceros = ValoresCero.valores_cero(df.loc[:, [Columnas.DOC_COMPR, Columnas.IMPORTE_ML]])
        return df[df[Columnas.DOC_COMPR].isin(ceros)]

    @staticmethod
    def valores_cero(df_valores: pd.DataFrame) -> list[str]:
        """Retorna los documentos cuyos importes suman valor 0.

        No modifica el dataframe recibido, ya que se puede necesitar el original.
        """
        suma = dinamica(df_valores, filas=Columnas.DOC_COMPR, valores=Columnas.IMPORTE_ML, fn="sum")
        return suma[suma[Columnas.IMPORTE_ML] == 0].index.to_list()

    def construir_lotes(self, df: pd.DataFrame) -> pd.DataFrame:
        """Construye los lotes de compensaciones para los registros que suman valor 0."""
        columnas_a_eliminar = ["RECUENTO", "TotalImporteEnML"]

        df = df.copy()  # El dataframe que recibe es el que tiene todo en valor 0
        df["RECUENTO"] = df.groupby(Columnas.DOC_COMPR)[Columnas.DOC_COMPR].transform("size")
        df["SUPERA_POSICIONES"] = df["RECUENTO"] > MAX_POSICIONES_ESTANDAR
        llave = df[Columnas.CENTRO_BENEFICIO].where(df["SUPERA_POSICIONES"], df[Columnas.DOC_COMPR])
        df[NUMERO_LOTE] = df[Columnas.LIB_MAYOR].astype(str) + llave.astype(str)

        df["SUPERA_POSICIONES"] = df["SUPERA_POSICIONES"].map({True: "SI", False: "NO"})  # Mapping
        df.drop(columns=columnas_a_eliminar, inplace=True, errors="ignore")  # Columnas auxiliares

        return df

    def aplicar_plantila(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()  # Crea un copia del dataframe para no modificar el original
        df[COLUMNAS_PLANTILLA] = None
        df[Plantilla.ID_PROCESO] = self._config.ID_PROCESO
        df[Plantilla.NO_DOCUMENTO] = df[Columnas.NO_DOCUMENTO]
        df[Plantilla.EJERCICIO] = df[Columnas.ANO]
        df[Plantilla.NUMERO_APUNTE_CONTABLE] = df[Columnas.ITEM]
        df[Plantilla.CUENTA] = self._config.NUMERO_CUENTA
        df[Plantilla.MONEDA] = self._config.MONEDA_PLANTILLA

        # Validar si el día de ejecución es mayor es el último dia del mes
        # El formato de la fecha tiene que ser dd.MM.yyyy para que SAP lo acepte
        if es_ultimo_dia_mes(datetime.now()):
            df[Plantilla.FECHA_DOCUMENTO] = datetime.now().strftime("%d.%m.%Y")
            df[Plantilla.FECHA_CONTABILIDAD] = datetime.now().strftime("%d.%m.%Y")

        return df[[NUMERO_LOTE] + COLUMNAS_PLANTILLA]  # Se agrega columna número de lote la inicio
