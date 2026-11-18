from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True, slots=True)
class TablaInsumo:
    nombre_tabla: str
    columnas: tuple[str, ...]
    filas: list[tuple]

    @classmethod
    def desde_dataframe(cls, hoja: str, df: pd.DataFrame) -> TablaInsumo:
        """Construye una TablaInsumo a partir de un DataFrame de pandas.

        Args:
            hoja (str): nombre de la hoja de origen, usado como nombre de la tabla.
            df (pd.DataFrame): DataFrame con los datos del insumo.

        Returns:
            TablaInsumo: instancia con las columnas del DataFrame y sus filas
            convertidas a tuplas, reemplazando los valores nulos (NaN) por None.
        """
        columnas = tuple(df.columns)
        filas = [
            tuple(None if pd.isna(v) else v for v in row) for row in df.itertuples(index=False)
        ]
        return cls(nombre_tabla=hoja, columnas=columnas, filas=filas)
