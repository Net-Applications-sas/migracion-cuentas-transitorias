import re
import time
from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum
from logging import getLogger

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.dominio.puertos.sap import SapInteraccionesPuerto
from app.libreria.excepciones import (
    ErrorElementoSapNoEncontrado,
    ErrorReporteTransitoriaCancelado,
    ErrorRpa,
)

logger = getLogger(__name__)


# Configuración de constantes y Enums
class VKey(IntEnum):
    ENTER = 0  # Simula un ENTER
    DETALLE_JOB = 2  # Simula un F2
    RECARGAR_PAGINA = 8  # Simula un F8
    MAS_OPCIONES_DESCARGA = 46  # Simula CTR+SHIFT+F10


class SelectoresSap:
    """Centraliza todos los selectores de SAP para facilitar mantenimiento y escalabilidad
    posterior. En caso de que los selectores cambien o muten en el tiempo"""

    USR = "wnd[0]/usr"
    ESTADO_REPORTE = "wnd[0]/usr/lbl[64,{fila}]"
    FECHA_REPORTE = "wnd[0]/usr/lbl[80,{fila}]"
    HORA_REPORTE = "wnd[0]/usr/lbl[91,{fila}]"
    COORDENADA_JOB = "wnd[0]/usr/lbl[37,{fila}]"
    CANTIDAD_PAGINAS = "wnd[0]/usr/lbl[44,3]"
    CAMPO_RANGO = "wnd[0]/usr/lbl[14,3]"
    BOTON_CONFIRMAR_1 = "wnd[1]/tbar[0]/btn[0]"
    BOTON_CONFIRMAR_2 = "wnd[2]/tbar[0]/btn[0]"
    BOTON_DESCARGA = "wnd[0]/tbar[1]/btn[48]"
    RADIO_ARCHIVO = (
        "wnd[1]/usr/subSUBSCREEN_STEPLOOP:SAPLSPO5:0150/sub:SAPLSPO5:0150/radSPOPLI-SELFLAG[1,0]"
    )
    CAMPO_RUTA = "wnd[1]/usr/ctxtDY_PATH"
    CAMPO_NOMBRE_ARCHIVO = "/app/con[0]/ses[0]/wnd[1]/usr/ctxtDY_FILENAME"
    CAMPO_HASTA_PAGINA = "wnd[1]/usr/txtDIS_TO"


@dataclass(frozen=True, slots=True)
class ConfigDescargarTransitoria:
    config: ConfiguracionApp
    ticket: int
    db: PuertoBaseDatos
    sap: SapInteraccionesPuerto


# Código principal para descarga de reporte
class DescargarReporteTransitoria:
    FILA_INICIO_TABLA = 3
    INCREMENTO_PAGINAS = 400
    NOMBRE_ARCHIVO_DEFAULT = "TransitoriaConsolidadoBase_{fecha}.xls"

    def __init__(self, config_descargar_transitoria: ConfigDescargarTransitoria) -> None:
        self._config = config_descargar_transitoria.config
        self._esquema = self._config.root.base_datos.esquema
        self._idticket = config_descargar_transitoria.ticket
        self._db = config_descargar_transitoria.db
        self._sap = config_descargar_transitoria.sap

    # Flujo principal para decargar el reporte de la transitoria en sap
    def descargar_reporte(self) -> None | str:
        logger.info("Descargando reporte transitoria desde SAP...")
        # 1. Iniciar transacción para descargar el reporte de transitoria
        # 2. Consultar fecha de programación del reporte
        self._sap.iniciar_transaccion(self._config.TRANSACCION_HISTORIAL)
        fecha_programacion = self._consultar_fecha_programacion()
        fila_reporte = self._buscar_fila_reporte_sap(fecha_programacion)
        self._esperar_hasta_terminado(fila_reporte)

        ruta = self._descargar_y_guardar(fila_reporte, fecha_programacion)
        logger.info(f"Reporte descargado y guardado en: {ruta}")
        return ruta if ruta else None

    ## Inicio de las sub-funciones para descargar el reporte transitoria
    def _esperar_hasta_terminado(self, fila: int) -> None:
        for intento in range(1, self._config.CANTIDAD_INTENTOS):
            logger.info("Esperando reporte. [%s/%s]", intento, self._config.CANTIDAD_INTENTOS)
            estado = self._obtener_estado_reporte(fila)
            logger.info("Estado del reporte %s", estado)

            if estado == "terminado":
                logger.info("Reporte terminado correctamente, procediendo a ser descargado")
                return

            if estado == "activo":
                self._sap.simular_key(vkey=VKey.RECARGAR_PAGINA)
                time.sleep(self._config.DELAY_BAJO * 60)  # Segundos en espera * 60 = minutos
                continue

            if estado == "cancelado":
                # -3 por las filas que ocupan los encabezados y los campos en blanco de la tabla
                logger.warning("El reporte de la fila %s fue cancelado", fila)
                raise ErrorReporteTransitoriaCancelado(f"Reporte previamente en la fila {fila}")

    def _obtener_estado_reporte(self, fila: int) -> str:
        return self._sap.obtener_campo(SelectoresSap.ESTADO_REPORTE.format(fila=fila))

    def _buscar_fila_reporte_sap(self, fecha_programacion: datetime) -> int:
        fecha_str = fecha_programacion.strftime("%d.%m.%Y")
        hora_str = fecha_programacion.strftime("%H:%M:%S")
        usr = self._sap.obtener_elemento(id_elemento=SelectoresSap.USR)

        for fila in range(self.FILA_INICIO_TABLA, usr.Children.Count):
            try:
                fec_reporte = self._sap.obtener_campo(SelectoresSap.FECHA_REPORTE.format(fila=fila))
                hora_reporte = self._sap.obtener_campo(SelectoresSap.HORA_REPORTE.format(fila=fila))
            except Exception as exc:
                logger.exception("No se encontró algúno de los elementos en la tabla historico")
                raise ErrorElementoSapNoEncontrado(str(exc)) from exc

            if fec_reporte == fecha_str and hora_reporte == hora_str:
                return fila

        raise ErrorRpa("No se encontró el reporte con la fecha %s y hora %s", fecha_str, hora_str)

    def _descargar_y_guardar(self, fila: int, fecha_programacion: datetime) -> str:
        try:
            self._abrir_detalle_job(fila)
            cantidad_paginas = self._calcular_cantidad_paginas()
            self._seleccionar_rango_paginas(cantidad_paginas)
            self._iniciar_proceso_descarga()
            ruta_archivo = self._configurar_ruta_y_nombre(fecha_programacion)
            self._confirmar_descarga()
            return ruta_archivo
        except Exception as exc:
            msg = f"Error guardando el reporte localmente: {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc

    def _abrir_detalle_job(self, fila: int) -> None:
        coordenada = SelectoresSap.COORDENADA_JOB.format(fila=fila)
        self._sap.obtener_elemento(id_elemento=coordenada).SetFocus()
        self._sap.simular_key(VKey.DETALLE_JOB)

    def _calcular_cantidad_paginas(self) -> int:
        texto = self._sap.obtener_campo(SelectoresSap.CANTIDAD_PAGINAS)
        solo_numeros = re.sub(r"\D", "", texto)
        return int(solo_numeros) + self.INCREMENTO_PAGINAS

    def _seleccionar_rango_paginas(self, cantidad_paginas: int) -> None:
        self._sap.obtener_elemento(id_elemento=SelectoresSap.CAMPO_RANGO).SetFocus()
        self._sap.simular_key(VKey.DETALLE_JOB)
        self._sap.simular_key(VKey.MAS_OPCIONES_DESCARGA)
        self._sap.llenar_campo(SelectoresSap.CAMPO_HASTA_PAGINA, str(cantidad_paginas))
        self._sap.clic(id_elemento=SelectoresSap.BOTON_CONFIRMAR_1)
        self._sap.clic(id_elemento=SelectoresSap.BOTON_CONFIRMAR_2)

    def _iniciar_proceso_descarga(self) -> None:
        self._sap.clic(id_elemento=SelectoresSap.BOTON_DESCARGA)
        self._sap.obtener_elemento(SelectoresSap.RADIO_ARCHIVO).Select()
        self._sap.clic(SelectoresSap.BOTON_CONFIRMAR_1)

    def _configurar_ruta_y_nombre(self, fecha_programacion: datetime) -> str:
        fecha_str = fecha_programacion.strftime("%d%m%Y_%H%M%S")
        carpeta_local = rf"{self._config.FOLDER_LOCAL}\{self._config.RUTA_TEMPORALES}"
        nombre_archivo = self.NOMBRE_ARCHIVO_DEFAULT.format(fecha=fecha_str)

        self._sap.llenar_campo(SelectoresSap.CAMPO_RUTA, valor=carpeta_local)
        self._sap.llenar_campo(SelectoresSap.CAMPO_NOMBRE_ARCHIVO, valor=nombre_archivo)
        return rf"{carpeta_local}\{nombre_archivo}"

    def _confirmar_descarga(self) -> None:
        self._sap.simular_key(VKey.ENTER)

    def _consultar_fecha_programacion(self) -> datetime:
        query = f"SELECT marca_programacion FROM {self._esquema}.ticket_insumo WHERE id_ticket = ?"

        try:
            resultado = self._db.seleccionar(consulta=query, parametros=(self._idticket,))
            if not resultado:
                raise ValueError("No se encontro fecha programación: ticket=[%s]", self._idticket)

            fecha = resultado[0][0]
            if not isinstance(fecha, datetime):
                raise TypeError(f"Se esperaba datetime, se recibió {type(resultado)}")

            return fecha
        except Exception as exc:
            msg = f"Error al consultar la fecha de programación del reporte en SAP: {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc
