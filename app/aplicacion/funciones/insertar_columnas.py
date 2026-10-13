from enum import StrEnum

import pandas as pd

from app.dominio.puertos.base_datos import PuertoBaseDatos


class ColumnasInforme(StrEnum):
    DOC_COMPRAS = "Doc.compr."
    NIT = "nit"
    RAZON_SOCIAL = "razon_social"
    DENOMINACION_COMPRAS = "denominacion_compras"
    LOG_COMPRAS = "logistico_compras"
    PUNTO_RECIBO = "punto_recibo"
    MAS_DIVISION = "masdivision"
    PROPIAS_TRANSVERSALES = "propmulti"


class InsertarColumnas:
    def __init__(self, db: PuertoBaseDatos, esquema: str) -> None:
        self._db = db
        self._esquema = esquema

    def insertar_nit(self, df: pd.DataFrame) -> pd.DataFrame:
        documentos = df[ColumnasInforme.DOC_COMPRAS].dropna().unique().astype(str).tolist()
        documentos = ",".join(f"'{doc}'" for doc in documentos)
        query = f"""SELECT documento_compras, nit 
        FROM {self._esquema}.nit 
        WHERE documento_compras IN ({documentos})"""

        resultado = self._db.seleccionar(consulta=query)
        lookup = {fila[0]: fila[1] for fila in resultado or []}
        df[ColumnasInforme.NIT] = df[ColumnasInforme.DOC_COMPRAS].astype(str).map(lookup)
        return df

    def insertar_razon_social(self, df: pd.DataFrame) -> pd.DataFrame:
        nits = df[ColumnasInforme.NIT].dropna().unique().astype(str).tolist()
        nits = ",".join(f"'{nit}'" for nit in nits)
        query = f"SELECT nit, razon_social FROM {self._esquema}.razon_social WHERE nit IN ({nits})"

        resultado = self._db.seleccionar(consulta=query)
        lookup = {fila[0]: fila[1] for fila in resultado or []}
        df[ColumnasInforme.RAZON_SOCIAL] = df[ColumnasInforme.NIT].astype(str).map(lookup)
        return df

    def insertar_denominacion_compras(self, df: pd.DataFrame) -> pd.DataFrame:
        return df

    def insertar_logistico_compas(self, df: pd.DataFrame) -> pd.DataFrame:
        documentos = df[ColumnasInforme.DOC_COMPRAS].dropna().unique().astype(str).tolist()
        documentos = ",".join(f"'{doc}'" for doc in documentos)
        query = f"""SELECT documento_compras, logistico_compras 
        FROM {self._esquema}.logistico_compras 
        WHERE documento_compras IN ({documentos})"""

        resultado = self._db.seleccionar(consulta=query)
        lookup = {fila[0]: fila[1] for fila in resultado or []}
        df[ColumnasInforme.LOG_COMPRAS] = df[ColumnasInforme.DOC_COMPRAS].astype(str).map(lookup)
        return df

    def insertar_punto_recibo(self, df: pd.DataFrame) -> pd.DataFrame:
        return df

    def insertar_mas_division(self, df: pd.DataFrame) -> pd.DataFrame:
        return df

    def insertar_propmulti(self, df: pd.DataFrame) -> pd.DataFrame:
        return df
