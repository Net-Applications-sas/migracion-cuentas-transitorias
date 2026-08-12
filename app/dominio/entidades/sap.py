from dataclasses import dataclass
from typing import Any, Protocol

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.infraestructura.erp.sap_gui import SapInteraccionesAdaptador


@dataclass(frozen=True)
class CredencialesSap:
    nombre_conexion: str  # Ejemplo: ERP=CORPORATIVO-CALIDAD
    cliente: str  # Ejemplo: 410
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


# Usar patrón composition para las inyección de parametros
@dataclass
class ProgramadorJobSap:
    configuracion: ConfiguracionApp
    id_ticket: int
    db: PuertoBaseDatos
    sap: SapInteraccionesAdaptador
