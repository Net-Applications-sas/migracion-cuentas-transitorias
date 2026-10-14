from enum import StrEnum
from pathlib import Path

import pandas as pd

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.puertos.base_datos import PuertoBaseDatos


class Columnas(StrEnum):
    DOC_COMPRAS = "Doc.compr."
    NIT = "nit"
    RAZON_SOCIAL = "razon_social"
    DENOMINACION_COMPRAS = "denominacion_compras"
    LOG_COMPRAS = "logistico_compras"
    PUNTO_RECIBO = "punto_recibo"
    MAS_DIVISION = "masdivision"
    PROPIAS_TRANSVERSALES = "propmulti"
    ORGANIZACION_COMPRAS = "org_compras"
    NOMBRE_NEGOCIO = "nombre_negocio"
    UNIDAD_DETALLADA = "unidad_detallada"
    SUB_DIVISION = "sub_division"
    CEBE = "CeBe"


class InsertarDatosEnColumnas:
    def __init__(
        self, config: ConfiguracionApp, db: PuertoBaseDatos, esquema: str, informe: Path
    ) -> None:
        self._config = config
        self._db = db
        self._esquema = esquema
        self._inform = informe

    def _leer_infome_base(self, nombre_hoja: str, cols: list[str] | None = None) -> pd.DataFrame:
        df = pd.read_excel(self._inform, sheet_name=nombre_hoja, usecols=cols, engine="openpyxl")
        return df

    def insertar_nit(self, df: pd.DataFrame) -> pd.DataFrame:
        documentos = df[Columnas.DOC_COMPRAS].dropna().unique().astype(str).tolist()
        documentos = ",".join(f"'{doc}'" for doc in documentos)
        query = f"""SELECT documento_compras, nit 
        FROM {self._esquema}.nit 
        WHERE documento_compras IN ({documentos})"""

        resultado = self._db.seleccionar(consulta=query)
        lookup = {fila[0]: fila[1] for fila in resultado or []}
        df[Columnas.NIT] = df[Columnas.DOC_COMPRAS].astype(str).map(lookup)
        return df

    def insertar_razon_social(self, df: pd.DataFrame) -> pd.DataFrame:
        nits = df[Columnas.NIT].dropna().unique().astype(str).tolist()
        nits = ",".join(f"'{nit}'" for nit in nits)
        query = f"SELECT nit, razon_social FROM {self._esquema}.razon_social WHERE nit IN ({nits})"

        resultado = self._db.seleccionar(consulta=query)
        lookup = {fila[0]: fila[1] for fila in resultado or []}
        df[Columnas.RAZON_SOCIAL] = df[Columnas.NIT].astype(str).map(lookup)
        return df

    def insertar_organizacion_compras(self, df: pd.DataFrame) -> pd.DataFrame:
        documentos = df[Columnas.DOC_COMPRAS].dropna().unique().astype(str).tolist()
        documentos = ",".join(f"'{doc}'" for doc in documentos)
        query = f"""SELECT documento_compras, organizacion_compras
        FROM {self._esquema}.nit
        WHERE documento_compras IN ({documentos})"""

        resultado = self._db.seleccionar(consulta=query)
        lookup = {fila[0]: fila[1] for fila in resultado or []}
        df[Columnas.ORGANIZACION_COMPRAS] = df[Columnas.DOC_COMPRAS].astype(str).map(lookup)
        return df

    def insertar_denominacion_compras(self, df: pd.DataFrame) -> pd.DataFrame:
        organizaciones = df[Columnas.ORGANIZACION_COMPRAS].dropna().unique().astype(str).tolist()
        organizaciones = ",".join(f"'{organizacion}'" for organizacion in organizaciones)
        query = f"""SELECT organizacion_compras, denominacion_compras
        FROM {self._esquema}.denominacion_compras
        WHERE organizacion_compras IN ({organizaciones})"""

        resultado = self._db.seleccionar(consulta=query)
        lookup = {fila[0]: fila[1] for fila in resultado or []}
        df[Columnas.DENOMINACION_COMPRAS] = (
            df[Columnas.ORGANIZACION_COMPRAS].astype(str).map(lookup)
        )
        return df

    def insertar_logistico_compas(self, df: pd.DataFrame) -> pd.DataFrame:
        documentos = df[Columnas.DOC_COMPRAS].dropna().unique().astype(str).tolist()
        documentos = ",".join(f"'{doc}'" for doc in documentos)
        query = f"""SELECT documento_compras, logistico_compras 
        FROM {self._esquema}.logistico_compras 
        WHERE documento_compras IN ({documentos})"""

        resultado = self._db.seleccionar(consulta=query)
        lookup = {fila[0]: fila[1] for fila in resultado or []}
        df[Columnas.LOG_COMPRAS] = df[Columnas.DOC_COMPRAS].astype(str).map(lookup)
        return df

    def insertar_punto_recibo(self, df: pd.DataFrame) -> pd.DataFrame:
        logisticos = df[Columnas.LOG_COMPRAS].dropna().unique().astype(str).tolist()
        logisticos = ",".join(f"'{logistico}'" for logistico in logisticos)
        query = f"""SELECT logistico_compras, punto_recibo
        FROM {self._esquema}.punto_recibo
        WHERE logistico_compras IN ({logisticos})"""

        resultado = self._db.seleccionar(consulta=query)
        lookup = {fila[0]: fila[1] for fila in resultado or []}
        df[Columnas.PUNTO_RECIBO] = df[Columnas.LOG_COMPRAS].astype(str).map(lookup)
        return df

    def insertar_propmulti(self, df: pd.DataFrame) -> pd.DataFrame:
        # 1. Leer archivo de Excel para obtener la información de organización de compras
        org_compras_df = self._leer_infome_base(
            self._config.NOMBRE_HOJA_PROPMULT, cols=["organizacion_compras", "prop_multi"]
        )
        # 2. Crear un diccionario de búsqueda a partir del DataFrame
        lookup = {fila[0]: fila[1] for fila in org_compras_df.itertuples(index=False)}
        df[Columnas.PROPIAS_TRANSVERSALES] = (
            df[Columnas.ORGANIZACION_COMPRAS].astype(str).map(lookup)
        )
        return df

    def insertar_unidad_detallada(self, df: pd.DataFrame) -> pd.DataFrame:
        unidad_detallada: pd.DataFrame = self._leer_infome_base(
            self._config.NOMBRE_HOJA_UNIDAD_DETALLADA, cols=["cebe", "unidad_detallada"]
        )
        lookup = {fila[0]: fila[1] for fila in unidad_detallada.itertuples(index=False)}
        df[Columnas.UNIDAD_DETALLADA] = df[Columnas.CEBE].astype(str).map(lookup)
        return df

    def insertar_subdivision(self, df: pd.DataFrame) -> pd.DataFrame:
        return df

    def insertar_nombre_negocio(self, df: pd.DataFrame) -> pd.DataFrame:
        return df
