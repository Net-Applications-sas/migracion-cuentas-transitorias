"""Carga la configuración de la aplicación consultando la tabla
`parametros` en la base de datos, y la valida/convierte usando el
modelo Pydantic `ConfiguracionApp` (app/domain/config_schema.py).

La tabla `parametros` solo necesita las columnas `nombre` y `valor`.
El tipo de cada parámetro ya no se guarda en la base de datos: vive
únicamente en `ConfiguracionApp`, como única fuente de verdad.

# todo: revisar los correos para asignación de notificaciones
"""

import logging

from pydantic import ValidationError

from app.dominio.configuracion import ConfiguracionApp, ConfiguracionRoot
from app.dominio.puertos.base_datos import PuertoBaseDatos

logger = logging.getLogger(__name__)


class ConexionBasedatos:
    """Carga los parámetros de configuración almacenados en la tabla
    `parametros` de la base de datos y los expone como una instancia
    tipada y validada de `ConfiguracionApp`."""

    def __init__(self, configuracion: ConfiguracionRoot, base_datos: PuertoBaseDatos) -> None:
        self._db = configuracion.base_datos
        self._base_datos = base_datos

    def obtener_correos_notificacion(self) -> tuple[list[str], list[str]]:
        # Retorna una tupla con los correos para notificación
        # posición tupla = contenido: 0=correos to, 1=correos cc
        logger.info("Consultando correos de destinatarios para notificación")
        consulta_correos_to = f"""SELECT correo FROM {self._db.esquema}.correos
        WHERE tipo_notificacion = 'TO'"""

        consulta_correos_cc = f"""SELECT correo FROM {self._db.esquema}.correos
        WHERE tipo_notificacion = 'CC'"""

        rows_to = self._base_datos.seleccionar(consulta=consulta_correos_to)
        rows_cc = self._base_datos.seleccionar(consulta=consulta_correos_cc)

        if not rows_to:  # Los correos de notificación directa son obligatorios
            logger.warning("No se han encontrado correos validos para validación")
            raise ValueError("Error en la obtención de correos para notificación")

        correos_to: list[str] = [str(row[0]).strip() for row in rows_to]
        correos_cc: list[str] = [str(row[0]).strip() for row in (rows_cc or [])]

        logger.info("Cantidad de correos para notificación directa: %s", len(correos_to))
        logger.info("Cantidad de correos para copia en notificación: %s", len(correos_cc))
        return correos_to, correos_cc

    def obtener_base_datos_config(self, config_raiz: ConfiguracionRoot) -> ConfiguracionApp:
        """Consulta la tabla `parametros` y construye un `ConfiguracionApp`
        validado. Lanza `ValueError` con un mensaje claro si faltan
        parámetros requeridos o si algún valor no se puede convertir
        al tipo declarado en `ConfiguracionApp`.

        Parámetros
        ----------
        config_raiz : ConfiguracionRoot
            Configuración raíz cargada desde `.env` (se inyecta como
            campo ``root`` en el modelo).
        """
        consulta = f"SELECT nombre, valor FROM {self._db.esquema}.parametros"
        logger.info("Consultando parámetros desde el esquema %s", self._db.esquema)
        rows = self._base_datos.seleccionar(consulta=consulta)

        if not rows:
            logger.exception("No se encontraron parámetros de configuración en la db")
            raise ValueError("No se encontraron parámetros de configuración en la db.")

        config_bruto: dict[str, str | ConfiguracionRoot] = {}
        for raw_row in rows:
            nombre, valor = str(raw_row[0]), str(raw_row[1])

            if not nombre or not str(nombre).strip():
                logger.debug("Se omite un parámetro sin nombre")
                continue

            config_bruto[nombre] = valor

        # Inyecta la configuración raíz (.env) dentro del modelo
        config_bruto["root"] = config_raiz

        try:
            config = ConfiguracionApp.model_validate(config_bruto)
        except ValidationError as error:
            logger.exception("La configuración de la base de datos no es válida")
            raise ValueError(
                f"Configuración inválida obtenida de la base de datos: {error}"
            ) from error

        logger.info("Se cargaron %s parámetros de configuración", len(config.model_dump()))
        return config
