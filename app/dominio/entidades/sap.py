from dataclasses import dataclass


@dataclass(frozen=True)
class CredencialesSap:
    nombre_conexion: str  # Ejemplo: ERP=CORPORATIVO-CALIDAD
    cliente: str  # Ejemplo: 410
    usuario: str
    contrasena: str
    lenguaje: str = "ES"


@dataclass
class SesionSap:
    esta_conectado: bool
    pid: int  # PID del proceso activo
    id_sesion: str | None = None
