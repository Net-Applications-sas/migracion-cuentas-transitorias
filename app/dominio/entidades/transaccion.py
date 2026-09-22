from dataclasses import dataclass

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.dominio.puertos.sap import SapInteraccionesPuerto


@dataclass(frozen=True, slots=True)
class ParametrosTransaccion:
    sap: SapInteraccionesPuerto
    config: ConfiguracionApp
    db: PuertoBaseDatos
    id_ticket: int
