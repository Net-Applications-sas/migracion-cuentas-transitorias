from pydantic_settings import BaseSettings, SettingsConfigDict

from app.domain.entities.database import DatabaseModel


class Settings(BaseSettings):
    # Tambien se pueden disponer configurandolas manulamente
    # Disponer las variables de configuración desde el archivo de entorno
    database: DatabaseModel

    # Carga las configuraciones que trae desde el archivo de entorno
    # Tiene que estar dispuesto en variables y tipo de variables para que hagan match
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", env_nested_delimiter="__"
    )
