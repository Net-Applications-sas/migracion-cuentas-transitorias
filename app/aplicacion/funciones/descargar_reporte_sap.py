import re
import time as general_time
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from enum import IntEnum, StrEnum
from logging import getLogger
from pathlib import Path

from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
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
    TERMINAR_TRANSACCION = 15


class EstadoReporte(StrEnum):
    TERMINADO = "terminado"
    CANCELADO = "cancelado"
    ACTIVO = "activo"


class SelectoresSap:
    """Centraliza todos los selectores de SAP para facilitar mantenimiento y escalabilidad
    posterior. En caso de que los selectores cambien o muten en el tiempo"""

    USR = "wnd[0]/usr"
    ESTADO_REPORTE = "wnd[0]/usr/lbl[64,{fila}]"
    FECHA_REPORTE = "wnd[0]/usr/lbl[80,{fila}]"
    HORA_REPORTE = "wnd[0]/usr/lbl[91,{fila}]"
    COORDENADA_JOB = "wnd[0]/usr/lbl[37,{fila}]"
    CANTIDAD_PAGINAS = "wnd[0]/usr/lbl[43,3]"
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
    DESVIACION_GENERACION_REPORTE = "wnd[0]/usr/lbl[115,{fila}]"


@dataclass(frozen=True, slots=True)
class ConfigDescargarReporte:
    config: ConfiguracionApp
    ticket: int
    db: PuertoBaseDatos
    sap: SapInteraccionesPuerto


# Código principal para descarga de reporte
class DescargarReporteTransitoria:
    FILA_INICIO_TABLA = 3
    INCREMENTO_PAGINAS = 400

    def __init__(self, config: ConfigDescargarReporte, reporte_extemporaneo: bool = False) -> None:
        self._config, self._reporte_extemporaneo = config.config, reporte_extemporaneo
        self._esquema = self._config.root.base_datos.esquema
        self._id_ticket = config.ticket
        self._db, self._sap = config.db, config.sap
        self._utils_db = UtilidadesDB(self._config, self._db)

    @property
    def nombre_archivo(self) -> str:
        nombre_base = "TransitoriaConsolidadoBase"
        if self._reporte_extemporaneo:
            nombre_base += "_EXTM"

        return nombre_base + "_{fecha}.csv"

    # Flujo principal para decargar el reporte de la transitoria en sap
    def descargar_reporte(self) -> str:
        """Descarga el reporte de transitoria desde SAP: espera su generación,
        localiza el job en el historial por fecha y hora, espera su estado
        terminado y exporta el CSV a la ruta temporal.

        Returns:
            str: ruta local completa del archivo CSV descargado.

        Raises:
            ErrorReporteTransitoriaCancelado: si el reporte fue cancelado o se
                agotaron los intentos de espera.
            ErrorRpa: si no se encuentra el reporte o falla la descarga local.
        """
        logger.info("Descargando reporte transitoria desde SAP...")
        # 1. Iniciar transacción para descargar el reporte de transitoria
        # 2. Consultar fecha de programación del reporte
        self._sap.iniciar_transaccion(self._config.TRANSACCION_HISTORIAL)

        # La fecha de guardado del archivo debe ser la fecha de gestión/ejecución actual
        fecha_programacion = self._utils_db._consultar_fecha_programacion(self._id_ticket)

        self._esperar_generacion_reporte_sap(fecha_programacion)
        fila_reporte = self._buscar_fila_reporte_sap(fecha_programacion)
        self._esperar_hasta_terminado(fila_reporte)
        ruta = self._descargar_y_guardar(fila_reporte, fecha_programacion)

        logger.info(f"Reporte descargado y guardado en: {ruta}")
        self._sap.simular_key(vkey=VKey.TERMINAR_TRANSACCION)
        return ruta

    def _esperar_generacion_reporte_sap(self, fecha_programacion) -> None:
        fecha_disponible = fecha_programacion + timedelta(minutes=self._config.ESPERA_REPORTE)
        segundos_espera = (fecha_disponible - datetime.now()).total_seconds()
        if segundos_espera > 0:
            general_time.sleep(segundos_espera)
            self._sap.simular_key(vkey=VKey.RECARGAR_PAGINA)

    def _esperar_hasta_terminado(self, fila: int) -> None:
        for intento in range(1, self._config.CANTIDAD_INTENTOS * 10):
            self._sap.simular_key(vkey=VKey.RECARGAR_PAGINA)

            logger.info("Esperando reporte. [%s/%s]", intento, self._config.CANTIDAD_INTENTOS)
            estado = self._obtener_estado_reporte(fila)
            logger.info("Estado del reporte %s", estado)

            if estado == EstadoReporte.TERMINADO:
                logger.info("Reporte terminado correctamente, procediendo a ser descargado")
                return

            if estado == EstadoReporte.ACTIVO:
                general_time.sleep(self._config.DELAY_BAJO * 10)  # Espera * 60 = minutos
                continue

            if estado == EstadoReporte.CANCELADO:
                # -3 por las filas que ocupan los encabezados y los campos en blanco de la tabla
                logger.warning("El reporte de la fila %s fue cancelado", fila)
                raise ErrorReporteTransitoriaCancelado(f"Reporte en fila {fila} cancelado")

        raise ErrorReporteTransitoriaCancelado("Se han agotado los intentos de espera para reporte")

    def _obtener_estado_reporte(self, fila: int) -> str:
        return self._sap.obtener_campo(SelectoresSap.ESTADO_REPORTE.format(fila=fila))

    def _calcular_hora_generacion_reporte(self, hora_sap: time, fila: int) -> datetime:
        id_campo = SelectoresSap.DESVIACION_GENERACION_REPORTE.format(fila=fila)
        desviacion = self._sap.obtener_campo(id_campo=id_campo)
        fecha_dummy = datetime.combine(datetime.min, hora_sap) - timedelta(seconds=int(desviacion))
        return fecha_dummy

    def _buscar_fila_reporte_sap(self, fecha_programacion: datetime) -> int:
        fecha_reporte = fecha_programacion.strftime("%d.%m.%Y")
        usr = self._sap.obtener_elemento(id_elemento=SelectoresSap.USR)

        for fila in range(self.FILA_INICIO_TABLA, usr.Children.Count):
            try:
                fecha_sap = self._sap.obtener_campo(SelectoresSap.FECHA_REPORTE.format(fila=fila))
                hora_sap = self._sap.obtener_campo(SelectoresSap.HORA_REPORTE.format(fila=fila))
            except Exception as exc:
                logger.exception("No se encontró algúno de los elementos en la tabla historico")
                raise ErrorElementoSapNoEncontrado(str(exc)) from exc

            if fecha_sap == fecha_reporte:
                logger.info("Se ha encontrado una registro en sap que coincide con la generación")
                hora_sap = datetime.strptime(hora_sap, "%H:%M:%S").time()
                hora_generacion = self._calcular_hora_generacion_reporte(hora_sap, fila)
                if hora_generacion.time() == fecha_programacion.time().replace(microsecond=0):
                    logger.info("Fecha y hora de sap coinciden con la generación de reporte")
                    return fila

        raise ErrorRpa("No se encontró reporte con fecha %s y hora %s", fecha_reporte)

    def _descargar_y_guardar(self, fila: int, fecha_programacion: datetime) -> str:
        try:
            self._abrir_detalle_job(fila)
            cantidad_paginas = self._calcular_cantidad_paginas()
            self._seleccionar_rango_paginas(cantidad_paginas)
            self._iniciar_proceso_descarga()
            ruta_archivo = self._configurar_ruta_y_nombre(fecha_programacion)
            self._eliminar_archivo_previo(ruta_archivo)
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
        fecha_str = fecha_programacion.strftime("%d%m%Y")
        carpeta_local = rf"{self._config.FOLDER_LOCAL}\{self._config.RUTA_TEMPORALES}"
        nombre_archivo = self.nombre_archivo.format(fecha=fecha_str)

        self._sap.llenar_campo(SelectoresSap.CAMPO_RUTA, valor=carpeta_local)
        self._sap.llenar_campo(SelectoresSap.CAMPO_NOMBRE_ARCHIVO, valor=nombre_archivo)
        return rf"{carpeta_local}\{nombre_archivo}"

    def _confirmar_descarga(self) -> None:
        self._sap.simular_key(VKey.ENTER)

    def _eliminar_archivo_previo(self, ruta: str) -> None:
        """Elimina el archivo destino para evitar el diálogo de reemplazo de SAP."""
        try:
            if Path(ruta).exists():
                logger.info("Eliminando archivo previo %s", ruta)
                Path(ruta).unlink(missing_ok=True)
        except Exception as exc:
            msg = f"No se pudo eliminar el archivo previo {ruta}"
            logger.exception(msg)
            raise ErrorRpa(f"{msg}: {exc}") from exc
