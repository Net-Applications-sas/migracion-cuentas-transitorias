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
        columnas = tuple(df.columns)
        filas = [
            tuple(None if pd.isna(v) else v for v in row)
            for row in df.itertuples(index=False)
        ]
        return cls(nombre_tabla=hoja, columnas=columnas, filas=filas)
