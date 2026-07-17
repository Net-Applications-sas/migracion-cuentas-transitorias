import logging
import re
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from app.aplicacion.funciones.parametros_config import ConfiguracionApp
from app.dominio.configuracion import Configuracion
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario
from app.libreria.excepciones import (
    ErrorHojasFaltanteEnArchivoInsumo,
    ErrorInsumoNoEncontrado,
)

logger = logging.getLogger(__name__)


class DespliegueAmbiente(HistoriaUsuario):
    def __init__(self, config: ConfiguracionApp, config_raiz: Configuracion) -> None:
        self._config = config
        self._config_raiz = config_raiz

    def ejecutar(self) -> None:
        logger.info("Iniciando ejecución %s", self.nombre)

        # Carpetas locales de ejecución
        root = self._config.FOLDER_LOCAL
        temp = f"{root}\\{self._config.RUTA_TEMPORALES}"
        carpetas_a_crear: tuple = (
            temp,
            self._config.RUTA_INPUT,
            self._config.RUTA_OUTPUT,
        )
        # Crea la carpetas necesarias para la ejecución
        self._crear_carpetas(carpetas_a_crear)

        if self._config.DEPURAR_LOGS:  # Se activa unicamente con la bandera
            self._depurar_logs(
                carpeta_logs=Path(self._config_raiz.logs.carpeta_raiz),
                dias_permanencia=self._config.TIEMPO_DIAS_DEPURAR_LOG,
            )

        # Validar el archivo de insumo inicial
        archivo_insumo = f"{self._config.RUTA_INPUT}\\{self._config.NOMBRE_INSUMO}.xlsx"
        self._archivo_configuracion(
            ruta_archivo=archivo_insumo, hojas=self._config.HOJAS_INSUMO
        )

        logger.info("Fin ejecución %s", self.nombre)

    @staticmethod
    def _crear_carpetas(carpetas_a_crear: tuple) -> None:
        # Crea todas las carpetas necesarias que se le indiquen en los parámetros
        for carpeta in carpetas_a_crear:
            if not (path := Path(carpeta)).exists():
                path.mkdir(parents=True, exist_ok=True)
                logger.info("Carpeta creada correctamente: %s", path)
            else:
                logger.debug("La carpeta ya existe: %s", path)

    @staticmethod
    def _depurar_logs(carpeta_logs: Path, dias_permanencia: int) -> None:
        # Depurar todos los logs dependiendo de la fecha limite de permanencia
        limite = datetime.now() - timedelta(days=dias_permanencia)
        patron = re.compile(r"(\d{8})")

        for archivo in carpeta_logs.rglob("*"):
            if not archivo.is_file():
                continue

            match = patron.search(string=archivo.stem)
            if not match:
                logger.info(
                    "El archivo %s no cumple con el patrón de depuración esperado",
                    archivo.name,
                )
                continue

            try:
                fecha_archivo = datetime.strptime(match.group(1), "%Y%m%d")
                if fecha_archivo < limite:
                    archivo.unlink()  # Eliminar el archivo
                    logger.info("Archivo %s eliminado correctamente", archivo.name)

            except ValueError:
                logger.warning("Error eliminando archivo %s", archivo.name)

    @staticmethod
    def _archivo_configuracion(ruta_archivo: str, hojas: list[str]):
        # Validar si el archivo de insumos iniciales se encuentra presente
        # Si no se encuentra presenta, se debería notificar al usuario
        # Notificación dirigida al usuario mediante error controlado
        archivo = Path(ruta_archivo)
        if not archivo.exists():
            logger.warning("Archivo insumo no encontrado correctamente en la carpeta")
            raise ErrorInsumoNoEncontrado(insumo=archivo.name)

        # Después de validar si el insumo fue encontrado, se tiene que validar las hojas
        hojas_faltantes = DespliegueAmbiente._validar_hojas_faltantes_insumo(
            archivo=pd.ExcelFile(ruta_archivo, engine="openpyxl"), hojas=hojas
        )

        logger.debug("Cantidad de hojas faltantes: %s", len(hojas_faltantes))
        if hojas_faltantes:
            raise ErrorHojasFaltanteEnArchivoInsumo(archivo.name, hojas_faltantes)

    @staticmethod
    def _depurar_elementos_temporales():
        # TODO: validar la necesidad de la implementación de esta función
        ...

    @staticmethod
    def _validar_hojas_faltantes_insumo(
        archivo: pd.ExcelFile, hojas: list[str]
    ) -> list[str]:
        # Validar las hojas faltantes en el archivo insumo
        # Si las hojas están incompletas se debe notificar por email
        # Notificación incluye el nombre de hojas faltantes y nombre insumo
        return [s for s in hojas if s not in archivo.sheet_names]
