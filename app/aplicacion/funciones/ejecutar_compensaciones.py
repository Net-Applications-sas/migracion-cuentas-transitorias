from enum import IntEnum, StrEnum
from logging import getLogger

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.transaccion import MesajesErrorSap
from app.infraestructura.erp.sap_gui import SapInteraccionesAdaptador
from app.libreria.excepciones import ErrorRpa

logger = getLogger(__name__)


class VKeys(IntEnum):
    CERRAR = 15


class CamposSAP(StrEnum):
    RUTA_FICHERO = "wnd[0]/usr/ctxtP_FILE"  # Ruta interna temporal de SAP
    EJECUTAR = "wnd[0]/tbar[1]/btn[8]"


class EjecutarCompensaciones:
    KEYWORD_ERROR = "error"
    CANTIDAD_INTENTOS = 100
    TIEMPO_ENTRE_ESPERA = 5  # segundos

    def __init__(self, sap: SapInteraccionesAdaptador, config: ConfiguracionApp) -> None:
        self._sap, self._config = sap, config

    def ejecutar_compensacion(self, ruta_sap: str) -> None:
        """Ejecuta la transacción de compensaciones en SAP usando el archivo plano en `ruta`."""
        logger.info("Iniciando la ejecución de compensaciones en SAP con archivo: %s", ruta_sap)

        self._iniciar_transaccion_cargue_fichero()  # Inicia la transacción
        self._sap.llenar_campo(CamposSAP.RUTA_FICHERO, ruta_sap)
        self._sap.clic(CamposSAP.EJECUTAR)

        self._validar_inicio_compensaciones()  # Puede generar un error si no inicia la generación
        self._esperar_finalizacion_compensaciones()  # Iteración de espera

        self._sap.simular_key(VKeys.CERRAR)  # Cierra la ventana de ejecución de compensaciones

        logger.info("Compensaciones ejecutadas en SAP con archivo: %s", ruta_sap)

    def _iniciar_transaccion_cargue_fichero(self) -> None:
        self._sap.iniciar_transaccion(codigo=self._config.TX_EJECUTAR_COMPNESACIONES)

        # Validar si el usuario tiene acceso a la transacción
        if MesajesErrorSap.FALTA_AUTORIZACION in self._sap.obtener_texto_barra_estado().lower():
            msg = "Falta autorización para ejecutar la transacción de carge compensaciones"
            logger.error(msg)
            raise ErrorRpa(msg)

    def _notificar_validacion_manual(self) -> None:
        # Notificar los errores que se tienen para revisión manual
        # Si no tiene errores entonces se debe notificar exito
        # Ingresar al detalle de la ejecución cuando haya terminado la compensación
        pass

    def _crear_informe_finalizacion_compensaciones(self) -> None:
        # Capturar el texto de la barra de estado
        # Validar si hay error en la ejecución de compensaciones
        # Generar un informe de finalización de ejecución de compensaciones
        pass

    def _esperar_finalizacion_compensaciones(self) -> None:
        # Validar el tiempo de ejecución de compensaciones
        # Capturar botón de actualización
        # Capturar indicador de finalización de ejecución de compensaciones
        # Validar si finalizado o si hay error en la ejecución de compensaciones
        # Hacer trazabilidad del tiempo empleado en la ejecución de compensaciones

        pass

    def _validar_inicio_compensaciones(self) -> None:
        if self.KEYWORD_ERROR in (error := self._sap.obtener_texto_barra_estado().lower()):
            msg = f"Error realizando la ejecución de compensaciones en SAP {error}"
            logger.error(msg)
            raise ErrorRpa(msg)
