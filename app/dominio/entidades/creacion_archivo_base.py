from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LookupDB:
    origen: str
    destino: str
    tabla: str
    clave: str
    valor: str


@dataclass(frozen=True, slots=True)
class LookupHoja:
    origen: str
    destino: str
    nombre_hoja: str
    clave: str
    valor: str
