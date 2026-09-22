from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class ConfigCredencialesSap:
    conexion_corporativo: str
    conexion_salud: str
    cliente: str
    usuario: str
    contrasena_corporativo: str
    contrasena_salud: str


@dataclass(frozen=True)
class CredencialesSap:
    nombre_conexion: str
    cliente: str
    usuario: str
    contrasena: str
    lenguaje: str = "ES"


class SapProtocoloSesion(Protocol):
    def findById(self, id: str) -> Any: ...


@dataclass
class SesionSap:
    sesion_com: Any
    esta_conectado: bool
    pid: int  # PID del proceso activo
    id_sesion: str | None = None


@dataclass(frozen=True)
class CampoSap:
    path: str
    valor: str
