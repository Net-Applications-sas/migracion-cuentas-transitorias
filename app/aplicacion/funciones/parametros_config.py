"""Carga la configuración de la aplicación consultando la tabla
`parametros` en la base de datos, y la valida/convierte usando el
modelo Pydantic `ConfiguracionApp` (app/domain/config_schema.py).

La tabla `parametros` solo necesita las columnas `nombre` y `valor`.
El tipo de cada parámetro ya no se guarda en la base de datos: vive
únicamente en `ConfiguracionApp`, como única fuente de verdad.
"""

import logging

from pydantic import ValidationError

from app.dominio.configuracion import Configuracion, ConfiguracionApp
from app.dominio.puertos.base_datos import PuertoBaseDatos

logger = logging.getLogger(__name__)


class ConexionBasedatos:
    """Carga los parámetros de configuración almacenados en la tabla
    `parametros` de la base de datos y los expone como una instancia
    tipada y validada de `ConfiguracionApp`.
    """

    def __init__(
        self, configuracion: Configuracion, base_datos: PuertoBaseDatos
    ) -> None:
        self.__db = configuracion.base_datos
        self.__base_datos = base_datos

    def obtener_correos_notificacion(self) -> list[str]:
        consulta = f"SELECT correo FROM {self.__db.esquema}.correos"
        logger.info("Consultando correos de destinatarios para notificación")

        rows = self.__base_datos.seleccionar(consulta=consulta)
        if not rows:
            logger.exception("No se han encontrado correos validos para validación")
            raise ValueError("Error en la obtención de correos para notificación")

        correos = [str(row[0]).strip() for row in rows]
        logger.info("Se encontraron %s correos para notificación", len(correos))
        return correos

    def obtener_base_datos_config(self) -> ConfiguracionApp:
        """Consulta la tabla `parametros` y construye un `ConfiguracionApp`
        validado. Lanza `ValueError` con un mensaje claro si faltan
        parámetros requeridos o si algún valor no se puede convertir
        al tipo declarado en `ConfiguracionApp`.
        """
        consulta = f"SELECT nombre, valor FROM {self.__db.esquema}.parametros"

        logger.info("Consultando parámetros desde el esquema %s", self.__db.esquema)
        rows = self.__base_datos.seleccionar(consulta=consulta)

        if not rows:
            logger.exception("No se encontraron parámetros de configuración en la db")
            raise ValueError(
                "No se encontraron parámetros de configuración en la base de datos."
            )

        config_bruto: dict[str, str] = {}
        for raw_row in rows:
            nombre, valor = str(raw_row[0]), str(raw_row[1])

            if not nombre or not str(nombre).strip():
                logger.debug("Se omite un parámetro sin nombre")
                continue

            config_bruto[nombre] = valor

        try:
            config = ConfiguracionApp.model_validate(config_bruto)
        except ValidationError as error:
            logger.exception("La configuración de la base de datos no es válida")
            raise ValueError(
                f"Configuración inválida obtenida de la base de datos: {error}"
            ) from error

        logger.info(
            "Se cargaron %s parámetros de configuración",
            len(config.model_dump()),
        )
        return config
