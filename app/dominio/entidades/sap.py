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
    def findById(self, id: str) -> Any:
        """Busca y retorna un elemento de la sesión SAP por su identificador.

        Args:
            id (str): identificador del elemento en la GUI de SAP.

        Returns:
            Any: elemento COM encontrado en la sesión de SAP.
        """
        ...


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
