"""
Función para cargar compensaciones en SAP a partir de archivos planos generados.
Objetivo: cargar y monitorear el proceso de compensaciones en SAP, asegurando los regitros
"""

from enum import StrEnum
from logging import getLogger
from pathlib import Path

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.transaccion import MesajesErrorSap
from app.infraestructura.erp.sap_gui import SapInteraccionesAdaptador
from app.libreria.excepciones import ErrorRpa
from app.libreria.reintentos import reintentar

logger = getLogger(__name__)


class CamposSAP(StrEnum):
    FICHERO_FUENTE = "wnd[1]/usr/ctxtRCGFILETR-FTFRONT"
    FICHERO_DESTINO = "wnd[1]/usr/txtRCGFILETR-FTAPPL"
    FORMATO_TRANSFERENCIA = "wnd[1]/usr/ctxtRCGFILETR-FTFTYPE"
    BOTON_GUARDAR = "wnd[1]/tbar[0]/btn[14]"
    CHECK_SOBRE_ESCRIBIR = "wnd[1]/usr/chkRCGFILETR-IEFOW"


class CargarCompensacionesSAP:
    def __init__(self, config: ConfiguracionApp, sap: SapInteraccionesAdaptador) -> None:
        self._sap, self._config = sap, config

    def cargar_compensacion(self, ruta: str) -> None:
        """Carga los archivos planos de compensaciones en SAP y monitorea el proceso."""
        logger.info("Iniciando el proceso de cargue de compensaciones en SAP")

        @reintentar(veces=self._config.CANTIDAD_INTENTOS, segundos_espera=self._config.DELAY_MEDIO)
        def _reintentar() -> None:
            self._iniciar_transaccion_cargue_fichero()  # Solo carga el fichero plano en ruta de SAP
            self._cargar_archivo_plano(ruta)
            self._validar_cargue_compensaciones()  # Confirmar el cargue de compensaciones en SAP
            self._cerrar_transaccion_cargue_fichero()

        try:
            _reintentar()
        except ErrorRpa as e:
            msg = f"Error al iniciar la transacción de cargue de compensaciones en SAP: {e}"
            logger.error(msg)
            raise ErrorRpa(msg) from e

    def _iniciar_transaccion_cargue_fichero(self) -> None:
        self._sap.iniciar_transaccion(codigo=self._config.TX_CARGAR_COMPENSACIONES)

        # Validar si el usuario tiene acceso a la transacción
        if MesajesErrorSap.FALTA_AUTORIZACION in self._sap.obtener_texto_barra_estado().lower():
            msg = "Falta autorización para ejecutar la transacción de carge compensaciones"
            logger.error(msg)
            raise ErrorRpa(msg)

    def _cargar_archivo_plano(self, ruta: str) -> None:
        self._sap.llenar_campo(CamposSAP.FICHERO_FUENTE, ruta)
        ruta_destino = f"{self._config.PREFIJO_FICHERO}/{Path(ruta).name}"
        self._sap.llenar_campo(CamposSAP.FICHERO_DESTINO, ruta_destino)
        self._sap.llenar_campo(CamposSAP.FORMATO_TRANSFERENCIA, self._config.FORMATO_TRANSFERENCIA)

        self._sap.clic(CamposSAP.BOTON_GUARDAR)  # Guarda el archivo en SAP

    def _validar_cargue_compensaciones(self) -> None:
        """Valida si el cargue del archivo plano de compensaciones fue exitoso."""
        texto_barra_estado = self._sap.obtener_texto_barra_estado().lower()
        if "error" in texto_barra_estado:
            msg = f"Error al cargar el archivo de compensaciones en SAP: {texto_barra_estado}"
            logger.error(msg)
            raise ErrorRpa(msg)

    def _cerrar_transaccion_cargue_fichero(self) -> None:
        self._sap.clic("wnd[1]/tbar[0]/btn[12]")
