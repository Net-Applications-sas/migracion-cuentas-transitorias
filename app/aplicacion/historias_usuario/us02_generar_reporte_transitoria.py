import json
from collections.abc import Callable
from datetime import datetime
from enum import IntEnum
from logging import getLogger
from pathlib import Path

from typing_extensions import override

from app.aplicacion.funciones.descargar_reporte_sap import (
    ConfigDescargarReporte,
    DescargarReporteTransitoria,
)
from app.aplicacion.funciones.obtener_sesion_sap import obtener_sesion_sap
from app.aplicacion.funciones.programar_job_sap import ConfigProgramadorJob, ProgramadorJobSap
from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.interfaces.us import HistoriaUsuario
from app.infraestructura.erp.sap_gui import SapInteraccionesAdaptador
from app.libreria.excepciones import ErrorRpa
from app.libreria.reintentos import reintentar

logger = getLogger(__name__)


# Configuración de constantes
class EstadoInterno(IntEnum):
    PENDIENTE = 0
    COMPLETADO = 1


class SelectoresSap:
    CONFIRMAR_ELIMINACION = "wnd[1]/usr/btnSPOP-OPTION1"


class VKeys(IntEnum):
    SELECCIONAR_TODOS = 5
    ELIMINAR_JOBS = 14
    TERMINAR_TRANSACCION = 15


# Lógica de actividades principal para descargar reporte transitoria
class ProgramacionReporteSapUS02(HistoriaUsuario):
    MENSAJE_SIN_JOBS = "Seleccione una entrada válida para la consulta"
    codigo_hu = "HU02"

    def __init__(self, contexto_app: ContextoApp, informe_extemporaneo: bool = False) -> None:
        self._config = contexto_app.configuracion
        self._contexto_app, self._informe_extemporaneo = contexto_app, informe_extemporaneo
        self._db = contexto_app.basedatos
        self._esquema = self._config.root.base_datos.esquema
        self._utilsdb = UtilidadesDB(config=self._config, db=self._db)

    @override
    def ejecutar(self) -> None:
        # Validar que el contexto de ejecución fue asignado por HU00/US00
        if self._contexto_app.ctx_ejecucion is None:
            raise ValueError("No se encontró el contexto de ejecución para el ticket especificado")

        self._id_ticket = self._contexto_app.ctx_ejecucion.id_ticket
        self.sap_interaccion = obtener_sesion_sap(
            config=self._config,
            conexion=self._config.root.sap.conexion_corporativo,
            contrasena=self._config.root.sap.contrasena_corporativo,
        )

        contexto = self._cargar_contexto()
        sub_actividades: list[tuple[str, Callable[[dict], None]]] = [
            ("programacion", self._programar_reporte),
            ("descarga", self._descargar_reporte),
        ]

        try:
            for nombre, accion in sub_actividades:
                self._ejecutar_sub_actividad(contexto, nombre, accion)
        except Exception as exc:
            msg = f"Error generando el reporte de la transitoria {str(exc)}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc

    def _ejecutar_sub_actividad(
        self, contexto: dict, nombre: str, accion: Callable[[dict], None]
    ) -> None:
        sub_contexto = contexto.setdefault(nombre, {"estado": EstadoInterno.PENDIENTE})
        if sub_contexto["estado"] == EstadoInterno.COMPLETADO:
            logger.info("Sub-actividad %s ya completada, se omite su ejecución", nombre)
            return

        reintentar(self._config.CANTIDAD_INTENTOS)(accion)(sub_contexto)
        sub_contexto["estado"] = EstadoInterno.COMPLETADO
        self._utilsdb.actualizar_contexto_hu(self.codigo_hu, self._id_ticket, contexto)

    def _cargar_contexto(self) -> dict:
        contexto = self._utilsdb.obtener_contexto_hu(self.codigo_hu, self._id_ticket)
        return json.loads(contexto or "{}")

    @property
    def fecha_reporte(self) -> datetime:
        if self._contexto_app.ctx_ejecucion is None:
            raise ErrorRpa("No se ha cargado el contexto de ejecución")

        fecha_reporte = self._contexto_app.ctx_ejecucion.parametros_reporte.fecha
        if self._contexto_app.ctx_ejecucion.parametros_reporte.generar_extemporaneo:
            fecha_reporte = self._contexto_app.ctx_ejecucion.parametros_reporte.fecha_extemporaneo

        assert isinstance(fecha_reporte, datetime), "La fecha de reporte debe ser objeto datetime"
        return fecha_reporte

    def _programar_reporte(self, _: dict) -> None:
        config = ConfigProgramadorJob(self._config, self._id_ticket, self._db, self.sap_interaccion)
        programador = ProgramadorJobSap(config, self.fecha_reporte)

        self._limpiar_historial_jobs(self.sap_interaccion)
        programador.programar_job_sap()

    def _descargar_reporte(self, sub_contexto: dict) -> None:
        conf = ConfigDescargarReporte(self._config, self._id_ticket, self._db, self.sap_interaccion)
        descargar = DescargarReporteTransitoria(conf, self._informe_extemporaneo)
        ruta = descargar.descargar_reporte()

        if not Path(ruta).exists():
            raise ErrorRpa(f"El reporte transitoria {ruta} no encontrado localmente")

        sub_contexto["ruta"] = ruta

    # Sub-funciones para programar y descargar reporte de transitoria en Sap
    def _limpiar_historial_jobs(self, sap: SapInteraccionesAdaptador) -> None:
        logger.info("Limpiando historial de jobs generados en sap")

        try:
            sap.iniciar_transaccion(self._config.TRANSACCION_HISTORIAL)
            sap.simular_key(vkey=VKeys.SELECCIONAR_TODOS)
            sap.simular_key(vkey=VKeys.ELIMINAR_JOBS)

            # Captura mensaje de la barra de estado para validar si algún error
            msg_estado = sap.obtener_texto_barra_estado()
            if msg_estado == self.MENSAJE_SIN_JOBS:
                return

            sap.clic(id_elemento=SelectoresSap.CONFIRMAR_ELIMINACION)
            logger.info("Historial de jobs limpiado correctamente")
        except Exception as exc:
            logger.warning("Error limpiando el historial de jobs en sap %s", exc)
        finally:  # Termina la transacción independiente del resultado
            sap.simular_key(vkey=VKeys.TERMINAR_TRANSACCION)
