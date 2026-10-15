from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True, slots=True)
class Lookup:
    origen: str
    destino: str
    clave: str
    valor: str


@dataclass(frozen=True, slots=True)
class LookupDB(Lookup):
    tabla: str


@dataclass(frozen=True, slots=True)
class LookupHoja(Lookup):
    nombre_hoja: str


@dataclass(frozen=True, slots=True)
class LookupPersonalizado(LookupHoja):
    calcular: Callable[[pd.DataFrame, "LookupPersonalizado"], dict[str, object]]
