"""Realizar la consulta a la tabla parametros para realizar la configuración de
la aplicación, se realiza la consulta a la tabla"""

import logging

from app.domain.config import Settings
from app.domain.ports.database import PDataBase

logger = logging.getLogger(__name__)


class ParamsDatabase:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings  # type: ignore

    def get_database_config(self, database: PDataBase) -> dict:
        # Actualmente SQLServer es el motor de base de datos utilizado
        db = self.settings.database
        query = f"SELECT nombre, valor, tipo_dato FROM {db.schemaa}.parametros"
        logger.info("Consultando parámetros desde el esquema %s", db.schemaa)
        rows = database.select(query=query, cursor=database.connect())

        if rows is None:
            logger.error("No se encontraron parámetros de configuración en la base de datos")
            raise ValueError(
                "No se encontraron parámetros de configuración en la base de datos."
            )

        # Aplicar patrón match para realizar casting dependiendo del tipo de dato
        # indice 0: nombre variable
        # indice 1: valor variable
        # indice 2: tipo dato de variable
        config: dict = {}
        for row in rows:
            if not row[0] or not row[0].strip():
                logger.debug("Se omite un parámetro sin nombre")
                continue

            config[row[0]] = ValidadorParametro.validar(tipo_dato=row[2], valor=row[1])

        logger.info("Se cargaron %s parámetros de configuración", len(config))
        return config


def validar_string(valor: str) -> str:
    valor = str(valor)
    return valor


def validar_int(valor: str) -> int | str:
    try:
        result = int(valor)
        return result
    except Exception:
        return str(valor)


def validar_boolean(valor: str) -> int | str:
    try:
        result = bool(valor)
        return result
    except Exception:
        return str(valor)


def validar_list(valor: str) -> list[str] | str:
    try:
        result = valor.split("|")
        return result
    except Exception:
        return str(valor)


class ValidadorParametro:
    VALIDADORES = {
        "STRING": validar_string,
        "INT": validar_int,
        "BOOLEAN": validar_boolean,
        "LIST": validar_list,
    }

    @classmethod
    def validar(cls, tipo_dato: str, valor: str):
        validador = cls.VALIDADORES.get(tipo_dato, "STRING")
        return validador(valor)
