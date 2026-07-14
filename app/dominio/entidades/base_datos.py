from dataclasses import dataclass

from pydantic import BaseModel


@dataclass(frozen=True, slots=True)
class ModeloBaseDatos(BaseModel):
    ip: str
    usuario: str
    contrasena: str
    base_datos: str
    esquema: str


@dataclass(frozen=True, slots=True)
class ModeloParametrosBD:
    nombre: str
    valor: str
    descripcion: str | None
