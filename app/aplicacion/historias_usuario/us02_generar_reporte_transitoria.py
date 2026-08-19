import time
from logging import getLogger

from app.aplicacion.funciones.descargar_reporte_sap import (
    ConfigDescargarReporte,
    DescargarReporteTransitoria,
)
from app.aplicacion.funciones.login_sap import LoginSapFuncion
from app.aplicacion.funciones.programar_job_sap import ConfigProgramadorJob, ProgramadorJobSap
from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.entidades.sap import CredencialesSap
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario
from app.infraestructura.erp.sap_gui import SapInteraccionesAdaptador
from app.infraestructura.erp.sap_sesion import SapGuiScriptingAdapter
from app.libreria.excepciones import ErrorRpa
from app.libreria.reintentos import reintentar

logger = getLogger(__name__)


# Lógica de actividades principal para descargar reporte transitoria
class ProgramacionReporteSapUS02(HistoriaUsuario):
    codigo_hu = "HU02"
    TIPO_REVISION_USUARIO = "INFORME"  # cambiar dependiendo del tipo de reporte a gestionar

    def __init__(self, config: ConfiguracionApp, contexto_app: ContextoApp) -> None:
        self._config = config
        self._contexto_app = contexto_app
        self._db = contexto_app.basedatos
        self._esquema = config.root.base_datos.esquema

    def ejecutar(self) -> None:
        # Validar que el contexto de ejecución fue asignado por HU00/US00
        if self._contexto_app.ctx_ejecucion is None:
            raise ValueError("No se encontró el contexto de ejecución para el ticket especificado")

        self._id_ticket = self._contexto_app.ctx_ejecucion.id_ticket
        sap_interaccion = self._obtener_sesion_sap()  # Retorna el objeto COM con la sesión

        programador = ConfigProgramadorJob(self._config, self._id_ticket, self._db, sap_interaccion)
        programador_reporte = ProgramadorJobSap(programador)

        descargar = ConfigDescargarReporte(self._config, self._id_ticket, self._db, sap_interaccion)
        descargar_reporte = DescargarReporteTransitoria(descargar)

        self._programar_y_descargar_reporte(programador_reporte, descargar_reporte)
        self._actializar_revision_usuario_db()

    # Sub-funciones para programar y descargar reporte de transitoria en Sap
    def _actializar_revision_usuario_db(self) -> None:
        query = f"UPDATE {self._esquema}.ticket_insumo SET revision_usuario = ? WHERE id_ticket = ?"

        try:
            cursor = self._db.conectar()
            cursor.ejecutar(consulta=query, parametros=(self._id_ticket,))
            cursor.confirmar()
        except Exception as exc:
            msg = f"Error actualizando el campo de revision usuario en la base de datos {str(exc)}"
            raise ErrorRpa(msg) from exc

    def _programar_y_descargar_reporte(
        self, programador: ProgramadorJobSap, descargar: DescargarReporteTransitoria
    ) -> None:
        # todo: manejar sub estados internos en la hu mediante json para controlar subactividades
        for i in range(1, self._config.CANTIDAD_INTENTOS):  # Hasta 3 intentos (parametrizable)
            try:
                # 1. Programar Job en Sap usando la transacción asignada en la configuración
                # 2. Esperar a que termine el Job en Sap
                # 3. Descargar el reporte generado en Sap
                # programador.programar_job_sap()
                descargar.descargar_reporte()
            except Exception as exc:
                msg = f"Error generando el reporte de la transitoria {str(exc)}"
                logger.exception(msg)
                if i == self._config.CANTIDAD_INTENTOS:
                    logger.info("Cantidad de intentos permitidos se ha agotado sin tener reporte")
                    raise ErrorRpa(msg) from exc
                time.sleep(self._config.DELAY_ALTO)  # Esperar tiempo prudente para nuevo intento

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
