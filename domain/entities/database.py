from dataclasses import dataclass

from pydantic import BaseModel


@dataclass(frozen=True, slots=True)
class DatabaseModel(BaseModel):
    ip: str
    username: str
    password: str
    database: str
    schemaa: str


@dataclass(frozen=True, slots=True)
class ParametrosDataBaseModel:
    nombre: str
    valor: str
    descripcion: str | None
