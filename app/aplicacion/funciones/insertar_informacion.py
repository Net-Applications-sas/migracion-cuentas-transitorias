from dataclasses import astuple, dataclass
from enum import StrEnum
from pathlib import Path

import pandas as pd

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.puertos.base_datos import PuertoBaseDatos


@dataclass(frozen=True, slots=True)
class InsertartDesdeDataBase:
    df: pd.DataFrame
    columna_origen: str
    columna_destino: str
    tabla: str
    columna_clave: str
    columna_valor: str


@dataclass(frozen=True, slots=True)
class InsertarDesdeConfiguraciones:
    df: pd.DataFrame
    columna_origen: str
    columna_destino: str
    nombre_hoja: str
    columnas: list[str]


class Columnas(StrEnum):
    DOC_COMPRAS = "Doc.compr."
    NIT = "nit"
    RAZON_SOCIAL = "razon_social"
    DENOMINACION_COMPRAS = "denominacion_compras"
    LOG_COMPRAS = "logistico_compras"
    PUNTO_RECIBO = "punto_recibo"
    MAS_DIVISION = "masdivision"
    PROPIAS_TRANSVERSALES = "prop_multi"
    ORGANIZACION_COMPRAS = "org_compras"
    NOMBRE_NEGOCIO = "nombre_negocio"
    UNIDAD_DETALLADA = "unidad_detallada"
    SUB_DIVISION = "sub_division"
    CEBE = "CeBe"


class InsertarDatosEnColumnas:
    def __init__(self, config: ConfiguracionApp, db: PuertoBaseDatos, esquema: str) -> None:
        self._config = config
        self._db = db
        self._esquema = esquema
        self._informe: Path = Path(self._config.RUTA_INPUT) / f"{self._config.NOMBRE_INSUMO}.xlsx"

    def _leer_informe_base(
        self, nombre_hoja: str, columnas: list[str] | None = None
    ) -> pd.DataFrame:
        return pd.read_excel(
            self._informe, sheet_name=nombre_hoja, usecols=columnas, engine="openpyxl"
        )

    def _insertar_desde_bd(self, insercion: InsertartDesdeDataBase) -> pd.DataFrame:
        df, columna_origen, columna_destino, tabla, columna_clave, columna_valor = astuple(
            insercion
        )
        claves = df[columna_origen].dropna().astype(str).unique().tolist()
        lookup = self._consultar_lookup(tabla, columna_clave, columna_valor, claves)
        df[columna_destino] = df[columna_origen].astype("string").map(lookup)
        return df

    def _consultar_lookup(
        self, tabla: str, columna_clave: str, columna_valor: str, claves: list[str]
    ) -> dict[str, object]:
        if not claves:
            return {}

        marcadores = ", ".join("?" for _ in claves)
        consulta = f"""
            SELECT {columna_clave}, {columna_valor}
            FROM {self._esquema}.{tabla}
            WHERE {columna_clave} IN ({marcadores})
        """
        resultado = self._db.seleccionar(consulta=consulta, parametros=tuple(claves))
        return {str(fila[0]): fila[1] for fila in resultado or []}

    def _insertar_desde_configuraciones(
        self, insercion: InsertarDesdeConfiguraciones
    ) -> pd.DataFrame:
        df, columna_origen, columna_destino, nombre_hoja, columnas = astuple(insercion)
        informe = self._leer_informe_base(nombre_hoja, columnas)
        lookup = {str(fila[0]): fila[1] for fila in informe.itertuples(index=False, name=None)}
        df[columna_destino] = df[columna_origen].astype("string").map(lookup)
        return df

    def insertar_nit(self, df: pd.DataFrame) -> pd.DataFrame:
        insercion = InsertartDesdeDataBase(
            df, Columnas.DOC_COMPRAS, Columnas.NIT, "nit", "documento_compras", "nit"
        )
        return self._insertar_desde_bd(insercion)

    def insertar_razon_social(self, df: pd.DataFrame) -> pd.DataFrame:
        insercion = InsertartDesdeDataBase(
            df, Columnas.NIT, Columnas.RAZON_SOCIAL, "razon_social", "nit", "razon_social"
        )
        return self._insertar_desde_bd(insercion)

    def insertar_organizacion_compras(self, df: pd.DataFrame) -> pd.DataFrame:
        insercion = InsertartDesdeDataBase(
            df,
            Columnas.DOC_COMPRAS,
            Columnas.ORGANIZACION_COMPRAS,
            "nit",
            "documento_compras",
            "organizacion_compras",
        )
        return self._insertar_desde_bd(insercion)

    def insertar_denominacion_compras(self, df: pd.DataFrame) -> pd.DataFrame:
        insercion = InsertartDesdeDataBase(
            df,
            Columnas.ORGANIZACION_COMPRAS,
            Columnas.DENOMINACION_COMPRAS,
            "denominacion_compras",
            "organizacion_compras",
            "denominacion_compras",
        )
        return self._insertar_desde_bd(insercion)

    def insertar_logistico_compas(self, df: pd.DataFrame) -> pd.DataFrame:
        insercion = InsertartDesdeDataBase(
            df,
            Columnas.DOC_COMPRAS,
            Columnas.LOG_COMPRAS,
            "logistico_compras",
            "documento_compras",
            "logistico_compras",
        )
        return self._insertar_desde_bd(insercion)

    def insertar_punto_recibo(self, df: pd.DataFrame) -> pd.DataFrame:
        insercion = InsertartDesdeDataBase(
            df,
            Columnas.LOG_COMPRAS,
            Columnas.PUNTO_RECIBO,
            "punto_recibo",
            "logistico_compras",
            "punto_recibo",
        )
        return self._insertar_desde_bd(insercion)

    def insertar_propmulti(self, df: pd.DataFrame) -> pd.DataFrame:
        insercion = InsertarDesdeConfiguraciones(
            df,
            Columnas.ORGANIZACION_COMPRAS,
            Columnas.PROPIAS_TRANSVERSALES,
            self._config.NOMBRE_HOJA_PROPMULT,
            ["organizacion_compras", "prop_mult"],
        )
        return self._insertar_desde_configuraciones(insercion)

    def insertar_unidad_detallada(self, df: pd.DataFrame) -> pd.DataFrame:
        insercion = InsertarDesdeConfiguraciones(
            df,
            Columnas.CEBE,
            Columnas.UNIDAD_DETALLADA,
            self._config.NOMBRE_HOJA_UNIDAD_DETALLADA,
            ["cebe", "unidad_detallada"],
        )
        return self._insertar_desde_configuraciones(insercion)

    def insertar_sub_division(self, df: pd.DataFrame) -> pd.DataFrame:
        insercion = InsertarDesdeConfiguraciones(
            df,
            Columnas.UNIDAD_DETALLADA,
            Columnas.SUB_DIVISION,
            self._config.NOMBRE_HOJA_SUBDIVISION,
            ["unidad_detallada", "sub_division"],
        )
        return self._insertar_desde_configuraciones(insercion)

    def insertar_nombre_negocio(self, df: pd.DataFrame) -> pd.DataFrame:
        insercion = InsertarDesdeConfiguraciones(
            df,
            Columnas.UNIDAD_DETALLADA,
            Columnas.NOMBRE_NEGOCIO,
            self._config.NOMBRE_HOJA_SUBDIVISION,
            ["unidad_detallada", "nombre_negocio"],
        )
        return self._insertar_desde_configuraciones(insercion)
