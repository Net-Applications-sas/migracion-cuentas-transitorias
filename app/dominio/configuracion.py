from dataclasses import dataclass

from pydantic_settings import BaseSettings, SettingsConfigDict

from app.dominio.entidades.base_datos import ModeloBaseDatos
from app.dominio.entidades.correo import ConfigRemitenteCorreo


@dataclass(frozen=True, slots=True)
class ConfigLogging:
    carpeta_raiz: str
    mensaje_inicio: str
    mensaje_final: str


class Configuracion(BaseSettings):
    base_datos: ModeloBaseDatos
    logs: ConfigLogging
    ews: ConfigRemitenteCorreo

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", env_nested_delimiter="__"
    )
