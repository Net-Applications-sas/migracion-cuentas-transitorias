from abc import ABC, abstractmethod
from logging import getLogger
from pathlib import Path

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.puertos.sap import SapInteraccionesPuerto

logger = getLogger(__name__)


class Transaccion(ABC):
    """Contrato que debe cumplir toda transacción para poder ser ejecutada por la Tuberia ."""

    CODIGO_TX: str
    CODIGO_CERRAR_TX: int = 15

    # Nombre usado en los logs y las notificaciones de error
    @property
    def nombre(self) -> str:
        return self.__class__.__name__

    @abstractmethod
    def ejecutar(self) -> Path | None:
        """Ejecuta la lógica de negocio de la transacción.

        Returns:
            Path | None: ruta del archivo generado por la transacción,
            o None si no genera archivo.
        """
        raise NotImplementedError

    def finalizar(self, sap: SapInteraccionesPuerto) -> None:
        """Finaliza la transacción simulando la tecla de cierre en SAP.

        Args:
            sap (SapInteraccionesPuerto): puerto de interacciones SAP para
                simular la tecla que cierra la transacción.

        Returns:
            None: no retorna ningún valor.
        """
        logger.info(f"Finalizando transacción {self.nombre}")
        sap.simular_key(self.CODIGO_CERRAR_TX)

    def get_ruta_salida(self, config: ConfiguracionApp) -> Path:
        """Construye la ruta del archivo CSV temporal de salida de la transacción.

        Args:
            config (ConfiguracionApp): configuración de la aplicación con las
                rutas de trabajo (FOLDER_LOCAL, RUTA_TEMPORALES, NOMBRE_TMP_TX).

        Returns:
            Path: ruta completa del archivo CSV temporal de la transacción.
        """
        ruta_temporal = Path(config.FOLDER_LOCAL) / Path(config.RUTA_TEMPORALES)
        return ruta_temporal / f"{config.NOMBRE_TMP_TX}.csv"
