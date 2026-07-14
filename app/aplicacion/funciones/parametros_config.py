"""Carga la configuración de la aplicación consultando la tabla
`parametros` en la base de datos, y convierte cada valor al tipo de
dato Python correspondiente (STRING, INT, BOOLEAN, LIST)."""

import logging
from dataclasses import dataclass
from enum import StrEnum

from app.dominio.configuracion import Configuracion
from app.dominio.puertos.base_datos import PuertoBaseDatos

logger = logging.getLogger(__name__)
DiccionarioConfig = dict[str, str | int | bool | list[str]]


class TipoDato(StrEnum):
    """Tipos de dato soportados en la tabla `parametros`."""

    STRING = "STRING"
    INT = "INT"
    BOOLEAN = "BOOLEAN"
    LIST = "LIST"


@dataclass(frozen=True)
class FilaParametro:
    """Representa una fila cruda de la tabla `parametros`."""

    nombre: str
    valor: str
    tipo_dato: str


class ValidadorParametro:
    """Convierte el valor crudo (texto) de un parámetro al tipo Python
    correspondiente, según su `tipo_dato` registrado en base de datos.
    """

    _VALORES_VERDADEROS = {"true", "1", "si", "sí", "yes"}
    _VALORES_FALSOS = {"false", "0", "no"}

    @classmethod
    def validar(cls, tipo_dato: str, valor: str) -> str | int | bool | list[str]:
        try:
            tipo = TipoDato(tipo_dato.upper())
        except ValueError:
            logger.warning(
                "Tipo de dato desconocido '%s', se trata como STRING", tipo_dato
            )
            return cls._validar_string(valor)

        match tipo:
            case TipoDato.STRING:
                return cls._validar_string(valor)
            case TipoDato.INT:
                return cls._validar_int(valor)
            case TipoDato.BOOLEAN:
                return cls._validar_boolean(valor)
            case TipoDato.LIST:
                return cls._validar_list(valor)

    @staticmethod
    def _validar_string(valor: str) -> str:
        return str(valor)

    @staticmethod
    def _validar_int(valor: str) -> int | str:
        try:
            return int(valor)
        except (TypeError, ValueError):
            logger.warning(
                "Valor '%s' no es un entero válido, se conserva como texto", valor
            )
            return str(valor)

    @classmethod
    def _validar_boolean(cls, valor: str) -> bool | str:
        valor_normalizado = str(valor).strip().lower()

        if valor_normalizado in cls._VALORES_VERDADEROS:
            return True
        if valor_normalizado in cls._VALORES_FALSOS:
            return False

        logger.warning(
            "Valor '%s' no es un booleano reconocido, se conserva como texto", valor
        )
        return str(valor)

    @staticmethod
    def _validar_list(valor: str) -> list[str] | str:
        try:
            return [item.strip() for item in str(valor).split("|")]
        except AttributeError:
            logger.warning(
                "Valor '%s' no se pudo interpretar como lista, se conserva como texto",
                valor,
            )
            return str(valor)


class CargadorConfigBaseDatos:
    """Carga los parámetros de configuración almacenados en la tabla
    `parametros` de la base de datos y los expone como un diccionario
    con los tipos Python ya convertidos.
    """

    def __init__(
        self, configuracion: Configuracion, base_datos: PuertoBaseDatos
    ) -> None:
        self._bd = configuracion.base_datos
        self._base_datos = base_datos

    def obtener_correos_notificacion(self) -> list[str]:
        query = f"SELECT correo FROM {self._bd.esquema}.correos"
        logger.info("Consultando correos de destinatarios para notificación")

        filas = self._base_datos.seleccionar(consulta=query)
        if not filas:
            logger.exception("No se han encontrado correos válidos para notificación")
            raise ValueError("Error en la obtención de correos para notificación")

        correos = [str(fila[0]).strip() for fila in filas]
        logger.info("Se encontraron %s correos para notificación", len(correos))
        return correos

    def obtener_config_bd(self) -> DiccionarioConfig:
        query = f"SELECT nombre, valor, tipo_dato FROM {self._bd.esquema}.parametros"

        logger.info("Consultando parámetros desde el esquema %s", self._bd.esquema)
        filas = self._base_datos.seleccionar(consulta=query)

        if not filas:
            logger.exception("No se encontraron parámetros de configuración en la BD")
            raise ValueError(
                "No se encontraron parámetros de configuración en la base de datos."
            )

        config: DiccionarioConfig = {}
        for fila_cruda in filas:
            fila = FilaParametro(
                nombre=fila_cruda[0], valor=fila_cruda[1], tipo_dato=fila_cruda[2]
            )

            if not fila.nombre or not fila.nombre.strip():
                logger.debug("Se omite un parámetro sin nombre")
                continue

            config[fila.nombre] = ValidadorParametro.validar(
                tipo_dato=fila.tipo_dato, valor=fila.valor
            )

        logger.info("Se cargaron %s parámetros de configuración", len(config))
        return config
