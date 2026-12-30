from enum import StrEnum
from logging import getLogger
from pathlib import Path
from time import sleep

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.transaccion import MesajesErrorSap
from app.infraestructura.erp.sap_gui import SapInteraccionesAdaptador
from app.libreria.excepciones import ErrorRpa

logger = getLogger(__name__)


class CamposSAP(StrEnum):
    # Proceso de compensaciones en SAP
    RUTA_FICHERO = "wnd[0]/usr/ctxtP_FILE"  # Ruta interna temporal de SAP
    EJECUTAR = "wnd[0]/tbar[1]/btn[8]"
    TABLA_COMPENSACIONES_1 = "wnd[0]/usr/cntlPR_HEAD_CONTROL/shellcont/shell"
    CAMPO_USUARIO = "START_USER"
    TABLA_COMPENSACIONES_2 = "wnd[0]/usr/cntlPR_INTV_CONTROL/shellcont/shell"
    CAMPO_MENSAJES = "NO_OK_MSG"
    COLUMNA_TERMINADO = "XFINISHED"
    ACTUALIZAR = "wnd[0]/tbar[1]/btn[42]"

    # Gestion de descarga de reporte de compensaciones
    DESCARGA = "wnd[0]/usr/subSUBSCREEN:SAPLSBAL_DISPLAY:0101/cntlSAPLSBAL_DISPLAY_CONTAINER/shellcont/shell/shellcont[1]/shell"
    BOTON_EXPORTAR = "&MB_EXPORT"
    ITEM_DESCARGA = "&PC"
    FICH = "wnd[1]/usr/subSUBSCREEN_STEPLOOP:SAPLSPO5:0150/sub:SAPLSPO5:0150/radSPOPLI-SELFLAG[1,0]"

    # Guardar reporte en SAP
    RUTA_GUARDAR = "wnd[1]/usr/ctxtDY_PATH"
    NOMBRE_ARCHIVO = "wnd[1]/usr/ctxtDY_FILENAME"
    GUARDAR = "wnd[1]/tbar[0]/btn[0]"

    # Finalización
    FINALIZAR = "wnd[0]/tbar[0]/btn[15]"


class EjecutarCompensaciones:
    KEYWORD_ERROR = ["error", "complete"]

    def __init__(self, sap: SapInteraccionesAdaptador, config: ConfiguracionApp) -> None:
        self._sap, self._config = sap, config

    def ejecutar_compensacion(self, ruta_sap: str) -> dict:
        """Ejecuta la transacción de compensaciones en SAP usando el archivo plano en `ruta`."""
        logger.info("Iniciando la ejecución de compensaciones en SAP con archivo: %s", ruta_sap)

        self._iniciar_transaccion_cargue_fichero()  # Inicia la transacción
        self._sap.llenar_campo(CamposSAP.RUTA_FICHERO, ruta_sap)
        self._sap.clic(CamposSAP.EJECUTAR)

        self._validar_inicio_compensaciones()  # Puede generar un error si no inicia la generación
        resultado = self._finalizacion_compensaciones(ruta_sap)
        self._sap.clic(CamposSAP.FINALIZAR)  # Cierra la ventana de ejecución de compensaciones

        logger.info("Compensaciones ejecutadas en SAP con archivo: %s", ruta_sap)
        return resultado

    def _iniciar_transaccion_cargue_fichero(self) -> None:
        self._sap.iniciar_transaccion(codigo=self._config.TX_EJECUTAR_COMPNESACIONES)

        # Validar si el usuario tiene acceso a la transacción
        if MesajesErrorSap.FALTA_AUTORIZACION in self._sap.obtener_texto_barra_estado().lower():
            msg = "Falta autorización para ejecutar la transacción de carge compensaciones"
            logger.error(msg)
            raise ErrorRpa(msg)

    def _finalizacion_compensaciones(self, ruta_sap: str) -> dict:
        """Espera a que finalice la ejecución de compensaciones y posteriormente crear un informe
        para ser validado y enviado al área encargada.

        Returns: la ruta del reporte finalizado y guardado en la ubicación local de la máquina

        # 1. Ingresar al detalle de la transacción para validar finalización
        # 2. Dentro de un bucle se debe validar el estado de finalización
        # 3. Si finalizó entonces se debe crear un informe de la ejecución
        # 4. Si no finalizó entonces se debe esperar un tiempo y volver a validar refrescando
        """
        # Ingresa al detalle de la ejecución de compensaciones para validar finalización
        self._sap.activar_elemento_tabla(CamposSAP.TABLA_COMPENSACIONES_1, CamposSAP.CAMPO_USUARIO)
        self._sap.doble_clic_tabla(CamposSAP.TABLA_COMPENSACIONES_1)

        for intento in range(self._config.CANTIDAD_INTENTOS_COMPENSACIONES):
            logger.info(f"Intento {intento + 1} de validar finalización de compensaciones")

            terminado = self._sap.elemento_tabla(
                id_tabla=CamposSAP.TABLA_COMPENSACIONES_2,
                fila=0,
                columna=CamposSAP.COLUMNA_TERMINADO,
            )

            if terminado.lower() == "x":
                logger.info("Compensaciones finalizadas correctamente")
                # Retorna un diccionario con la información de errores y registros de la ejecución
                errs = self._sap.elemento_tabla(
                    id_tabla=CamposSAP.TABLA_COMPENSACIONES_2,
                    fila=0,
                    columna="NO_ERROR_MSG",
                )
                recs = self._sap.elemento_tabla(
                    id_tabla=CamposSAP.TABLA_COMPENSACIONES_2,
                    fila=0,
                    columna="NO_OK_MSG",
                )
                ruta = self._guardar_informe_compensaciones(ruta_sap)  # Genera el informe
                return {"errores": errs, "registros": recs, "archivo": ruta}

            self._sap.clic(CamposSAP.ACTUALIZAR)  # Refresca la tabla para validar nuevamente
            logger.info("Compensaciones no finalizadas actualmente, se procede a esperar")
            logger.info("Esperando %s segundos antes del siguiente", self._config.DELAY_BAJO)
            sleep(self._config.DELAY_ALTO)
        else:
            msg = "No se logró finalizar la ejecución de compensaciones en SAP"
            logger.error(msg)
            raise ErrorRpa(msg)

    def _guardar_informe_compensaciones(self, ruta_sap: str) -> str:
        """Ingresa al detalle de la ejecución de compensaciones y genera el informe descargable en
        formato csv, el informe debe guardarse en la ubicación local de la máquina y retornar la
        ruta del archivo generado.

        Returns: la ruta del archivo generado
        """
        # Generación de datos para guardar el reporte localmente
        ruta = Path(self._config.FOLDER_LOCAL) / self._config.RUTA_TEMPORALES
        nombre = f"{Path(ruta_sap).stem}.csv"

        self._sap.activar_elemento_tabla(CamposSAP.TABLA_COMPENSACIONES_2, CamposSAP.CAMPO_MENSAJES)
        self._sap.doble_clic_tabla(CamposSAP.TABLA_COMPENSACIONES_2)
        self._sap.boton_barra_herramientas(
            id_barra=CamposSAP.DESCARGA,
            id_boton=CamposSAP.BOTON_EXPORTAR,
            id_opcion=CamposSAP.ITEM_DESCARGA,
        )
        self._sap.seleccionar_radio(CamposSAP.FICH)
        self._sap.clic(CamposSAP.GUARDAR)

        # Configuración local para generar el fichero local
        self._sap.llenar_campo(CamposSAP.RUTA_GUARDAR, str(ruta))
        self._sap.llenar_campo(CamposSAP.NOMBRE_ARCHIVO, nombre)
        self._sap.clic(CamposSAP.GUARDAR)
        return str(ruta / nombre)  # Ruta completa del archivo generado

    def _validar_inicio_compensaciones(self) -> None:
        """Ejecuta un error en caso de encontrar un inicio se sesión que tenga una novedad"""
        error = self._sap.obtener_texto_barra_estado().lower()
        if any(keyword in error for keyword in self.KEYWORD_ERROR):
            msg = f"Error realizando la ejecución de compensaciones en SAP {error}"
            logger.error(msg)
            raise ErrorRpa(msg)
