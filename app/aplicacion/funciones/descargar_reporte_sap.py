import time
from dataclasses import dataclass
from datetime import datetime
from logging import getLogger

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.dominio.puertos.sap import SapInteraccionesPuerto
from app.libreria.excepciones import ErrorElementoSapNoEncontrado, ErrorRpa

logger = getLogger(__name__)


class DescargarReporteVKey:
    RECARGAR_PAGINA = 8  # Simula un F8
    DETALLE_JOB = 2  # Simula un F2
    MAS_OPCIONES_DESCARGA = (49, 12)  # 0=Simula un ctr+shift 1=Simula F10


@dataclass(frozen=True, slots=True)
class ConfigDescargarTransitoria:
    config: ConfiguracionApp
    ticket: int
    db: PuertoBaseDatos
    sap: SapInteraccionesPuerto


class DescargarReporteTransitoria:
    def __init__(self, config_descargar_transitoria: ConfigDescargarTransitoria) -> None:
        self._config = config_descargar_transitoria.config
        self._esquema = self._config.root.base_datos.esquema
        self._id_ticket = config_descargar_transitoria.ticket
        self._db = config_descargar_transitoria.db
        self._sap = config_descargar_transitoria.sap

    def descargar_reporte(self) -> None:
        logger.info("Descargando reporte transitoria desde SAP...")

        # 1. Iniciar transacción para descargar el reporte de transitoria
        # 2. Consultar fecha de programación del reporte
        self._sap.iniciar_transaccion(self._config.TRANSACCION_HISTORIAL)
        fecha_programacion = self._consultar_fecha_programacion()
        fila_reporte = self._buscar_reporte_en_sap(fecha_programacion)
        self.esperar_generacion_reporte(fila_reporte)
        reporte = self._guardar_reporte_locamente(fila_reporte, self._config.RUTA_TEMPORALES)

        logger.info(f"Reporte descargado y guardado en: {reporte}")

    def esperar_generacion_reporte(self, fila_reporte: int) -> None:
        for i in range(self._config.CANTIDAD_INTENTOS):
            logger.info("Esperando generación reporte. [%s/%s]", i, self._config.CANTIDAD_INTENTOS)
            estado_reporte = self._sap.obtener_campo(f"wnd[0]/usr/lbl[64,{fila_reporte}]")
            logger.info("Estado del reporte %s", estado_reporte)

            if estado_reporte == "terminado":
                logger.info("Reporte terminado correctamente, procediendo a ser descargado")
                break

            if estado_reporte == "activo":
                self._sap.simular_key(vkey=DescargarReporteVKey.RECARGAR_PAGINA)
                time.sleep(self._config.DELAY_BAJO * 60)  # Segundos en espera * 60 = minutos

            if estado_reporte == "cancelado":
                # -3 por las filas que ocupan los encabezados y los campos en blanco de la tabla
                logger.warning("El reporte de la fila %s fue cancelado", fila_reporte - 3)
                # todo: contolar el estado cuando el reporte es cancelado
                raise NotImplementedError

    def _buscar_reporte_en_sap(self, fecha_programacion: datetime) -> int:
        # Retorna las coordenadas del reporte cuando hace match para la descarga
        # Si no se encuentra se tiene que generar el reporte nuevamente
        fila_reporte = None
        usr = self._sap.obtener_elemento(id_elemento="wnd[0]/usr")
        for i in range(3, usr.Children.Count):
            try:
                fecha_reporte = self._sap.obtener_campo(f"wnd[0]/usr/lbl[80,{i}]")
                hora_reporte = self._sap.obtener_campo(f"wnd[0]/usr/lbl[91,{i}]")
            except Exception as exc:
                logger.exception("No se encontró algúno de los elementos en la tabla historico")
                raise ErrorElementoSapNoEncontrado(str(exc)) from exc

            coincidencia_fecha = fecha_reporte == fecha_programacion.strftime("%d.%m.%Y")
            coincidencia_hora = hora_reporte == fecha_programacion.strftime("%H:%M:%S")

            # Si todos los campos coinciden es el reporte que se necesita
            if coincidencia_fecha and coincidencia_hora:
                fila_reporte = i
                break

        if fila_reporte is None:
            raise ValueError("El id reporte no es valido, no se ha encontrado elemento en sap")

        return fila_reporte

    def _guardar_reporte_locamente(self, fila_reporte: int, folder_local: str) -> None:
        # Id elemento que coincide con reporte generado
        coordenada_sap = f"wnd[0]/usr/lbl[37,{str(fila_reporte)}]"

        try:
            self._sap.obtener_elemento(id_elemento=coordenada_sap).SetFocus()
            self._sap.simular_key(DescargarReporteVKey.DETALLE_JOB)

            cantidad_paginas = self._sap.obtener_campo("wnd[0]/usr/lbl[43,3]")

            self._sap.obtener_elemento(id_elemento="wnd[0]/usr/lbl[14,3]").SetFocus()
            self._sap.simular_key(DescargarReporteVKey.DETALLE_JOB)

            self._sap.simular_key(DescargarReporteVKey.MAS_OPCIONES_DESCARGA[0])
            self._sap.simular_key(DescargarReporteVKey.MAS_OPCIONES_DESCARGA[1])

            self._sap.llenar_campo("wnd[1]/usr/txtDIS_TO", cantidad_paginas)

            self._sap.clic(id_elemento="wnd[1]/tbar[0]/btn[0]")
            self._sap.clic(id_elemento="wnd[2]/tbar[0]/btn[0]")
            self._sap.clic(id_elemento="wnd[0]/tbar[1]/btn[48]")

            self._sap.obtener_elemento(
                "wnd[1]/usr/subSUBSCREEN_STEPLOOP:SAPLSPO5:0150/sub:SAPLSPO5:0150/radSPOPLI-SELFLAG[1,0]"
            ).Select()
            self._sap.clic("wnd[1]/tbar[0]/btn[0]")

            self._sap.llenar_campo(id_campo="wnd[1]/usr/ctxtDY_PATH", valor=folder_local)
            self._sap.llenar_campo("/app/con[0]/ses[0]/wnd[1]/usr/ctxtDY_FILENAME", "Test.xls")
        except Exception as exc:
            msg = f"Error guardando el reporte localmente: {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc

    def _consultar_fecha_programacion(self) -> datetime:
        query = f"SELECT marca_programacion FROM {self._esquema}.ticket_insumo WHERE id_ticket = ?"

        try:
            fecha_programacion = self._db.seleccionar(consulta=query, parametros=(self._id_ticket,))
            if not fecha_programacion:
                raise ValueError("No se encontro fecha programación: ticket=[%s]", self._id_ticket)

            assert isinstance(fecha_programacion[0][0], datetime)
            return fecha_programacion[0][0]
        except Exception as exc:
            msg = f"Error al consultar la fecha de programación del reporte en SAP: {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc
