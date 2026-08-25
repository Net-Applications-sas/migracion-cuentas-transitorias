import json
from enum import IntEnum, StrEnum
from logging import getLogger
from pathlib import Path

from app.aplicacion.funciones.descargar_reporte_sap import (
    ConfigDescargarReporte,
    DescargarReporteTransitoria,
)
from app.aplicacion.funciones.login_sap import LoginSapFuncion
from app.aplicacion.funciones.programar_job_sap import ConfigProgramadorJob, ProgramadorJobSap
from app.aplicacion.funciones.utilidades_historias_usuario import UtilidadesHU
from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.entidades.sap import CredencialesSap
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario
from app.infraestructura.erp.sap_gui import SapInteraccionesAdaptador
from app.infraestructura.erp.sap_sesion import SapGuiScriptingAdapter
from app.libreria.excepciones import ErrorReporteTransitoriaCancelado, ErrorRpa
from app.libreria.reintentos import reintentar

logger = getLogger(__name__)


# Configuración de constantes
class TipoRevisionUsuario(StrEnum):
    INFORME = "INFORME"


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

    def __init__(self, config: ConfiguracionApp, contexto_app: ContextoApp) -> None:
        self._config = config
        self._contexto_app = contexto_app
        self._db = contexto_app.basedatos
        self._esquema = config.root.base_datos.esquema
        self._utilshu = UtilidadesHU(config=config, db=self._db)

    def ejecutar(self) -> None:
        # Validar que el contexto de ejecución fue asignado por HU00/US00
        if self._contexto_app.ctx_ejecucion is None:
            raise ValueError("No se encontró el contexto de ejecución para el ticket especificado")

        self._id_ticket = self._contexto_app.ctx_ejecucion.id_ticket
        sap_interaccion = self._obtener_sesion_sap()  # Retorna el objeto COM con la sesión
        self._limpiar_historial_jobs(sap_interaccion)  # Limpia todo el historial antes programar

        programador = ConfigProgramadorJob(self._config, self._id_ticket, self._db, sap_interaccion)
        programador_reporte = ProgramadorJobSap(programador)

        descargar = ConfigDescargarReporte(self._config, self._id_ticket, self._db, sap_interaccion)
        descargar_reporte = DescargarReporteTransitoria(descargar)

        self._programar_y_descargar_reporte(programador_reporte, descargar_reporte)
        self._actualizar_revision_usuario_db()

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

    def _actualizar_revision_usuario_db(self) -> None:
        query = f"UPDATE {self._esquema}.ticket_insumo SET revision_usuario = ? WHERE id_ticket = ?"
        cursor = self._db.conectar()

        try:
            cursor.ejecutar(query, parametros=(TipoRevisionUsuario.INFORME, self._id_ticket))
            cursor.confirmar()
        except Exception as exc:
            msg = f"Error actualizando el campo de revision usuario en la base de datos {str(exc)}"
            raise ErrorRpa(msg) from exc
        finally:
            cursor.cerrar()

    def _programar_y_descargar_reporte(
        self, programador: ProgramadorJobSap, descargar: DescargarReporteTransitoria
    ) -> None:
        # Obtener el contexto de la histora de usuario
        resultado = self._utilshu.obtener_contexto_hu(self.codigo_hu, self._id_ticket)
        contexto = resultado if resultado else '{"programacion": 0, "descarga": 0, "ruta":""}'
        contexto_dict: dict = json.loads(contexto)

        @reintentar(veces=self._config.CANTIDAD_INTENTOS, segundos_espera=self._config.DELAY_ALTO)
        def _intento() -> None:
            # 1. Programar Job en Sap usando la transacción asignada en la configuración
            # 2. Esperar a que termine el Job en Sap
            # 3. Descargar el reporte generado en Sap
            if contexto_dict["programacion"] == 0:
                programador.programar_job_sap()
                contexto_dict["programacion"] = 1
                self._utilshu.actualizar_contexto_hu(self.codigo_hu, self._id_ticket, contexto_dict)

            if contexto_dict["descarga"] == 0:
                try:
                    ruta = descargar.descargar_reporte()
                except ErrorReporteTransitoriaCancelado:
                    # El job fue cancelado en sap, se necesita iniciar una nueva descarga
                    contexto_dict["programacion"] = 0
                    self._utilshu.actualizar_contexto_hu(
                        self.codigo_hu, self._id_ticket, contexto_dict
                    )
                    raise  # El decorador intenta nuevamente un ciclo completo

                if not Path(ruta).exists():
                    raise ErrorRpa(f"El reporte transitoria {ruta} no encontrado localmente")
                contexto_dict["descarga"], contexto_dict["ruta"] = 1, ruta
                self._utilshu.actualizar_contexto_hu(self.codigo_hu, self._id_ticket, contexto_dict)

        try:
            _intento()
        except Exception as exc:
            msg = f"Error generando el reporte de la transitoria {str(exc)}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc

    @reintentar()
    def _obtener_sesion_sap(self) -> SapInteraccionesAdaptador:
        sap_logon = SapGuiScriptingAdapter(ruta_local_sap=self._config.EJECUTABLE_SAP)
        credenciales_sap = CredencialesSap(
            nombre_conexion=self._config.root.sap.nombre_conexion,
            cliente=self._config.root.sap.cliente,
            usuario=self._config.root.sap.usuario,
            contrasena=self._config.root.sap.contrasena,
        )
        # Iniciar sesión en SAP usando SAPGUIScripting.
        sesion_sap = LoginSapFuncion(conector=sap_logon).ejecutar(credenciales=credenciales_sap)
        return SapInteraccionesAdaptador(sesion_sap)
