from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.dominio.puertos.sap import SapInteraccionesPuerto


@dataclass(frozen=True, slots=True)
class ParametrosTransaccion:
    sap: SapInteraccionesPuerto
    config: ConfiguracionApp
    db: PuertoBaseDatos
    id_ticket: int
    ruta_insumo: Path


class MesajesErrorSap(StrEnum):
    FALTA_AUTORIZACION = "falta autorización"
