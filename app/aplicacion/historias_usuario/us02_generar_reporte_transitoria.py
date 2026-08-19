from enum import StrEnum
from logging import getLogger

from app.aplicacion.funciones.descargar_reporte_sap import (
    ConfigDescargarTransitoria,
    DescargarReporteTransitoria,
)
from app.aplicacion.funciones.login_sap import LoginSapFuncion
from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.entidades.sap import CredencialesSap
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario
from app.infraestructura.erp.sap_gui import SapInteraccionesAdaptador
from app.infraestructura.erp.sap_sesion import SapGuiScriptingAdapter
from app.libreria.reintentos import reintentar

logger = getLogger(__name__)


class TiposSap(StrEnum):
    texto = "texto"


CAMPOS_SAP = {
    "cuenta_mayor": {"path": "wnd[0]/usr/ctxtSD_SAKNR-LOW"},
    "fecha_reporte": {"path": "wnd[0]/usr/ctxtPA_STIDA"},
    "layout": {"path": "wnd[0]/usr/ctxtPA_VARI"},
    "cuenta": {"path": "wnd[0]/usr/ctxtSD_BUKRS-LOW"},
}


class ProgramacionReporteSapUS02(HistoriaUsuario):
    codigo_hu = "HU02"

    def __init__(self, config: ConfiguracionApp, contexto_app: ContextoApp) -> None:
        self._config = config
        self._contexto_app = contexto_app
        self._db = contexto_app.basedatos

    def ejecutar(self) -> None:
        # Validar que el contexto de ejecución fue asignado por HU00/US00
        if self._contexto_app.ctx_ejecucion is None:
            raise ValueError("No se encontró el contexto de ejecución para el ticket especificado")

        self._id_ticket = self._contexto_app.ctx_ejecucion.id_ticket

        # Inicio acciones generación reporte transitoria bajo transacción indicada
        sap_interaccion = self._obtener_sesion_sap()  # Retorna el objeto COM con la sesión

        # 1. Programar Job en Sap usando la transacción asignada en la configuración
        # generador_reporte_transitoria = ProgramarJobSap(
        #     ProgramadorJobSap(self._config, self._id_ticket, self._db, sap_interaccion)
        # )
        # generador_reporte_transitoria.programar_job_sap()
        # 2. Esperar a que termine el Job en Sap
        # 3. Descargar el reporte generado en Sap
        descargar_transitoria = DescargarReporteTransitoria(
            ConfigDescargarTransitoria(self._config, self._id_ticket, self._db, sap_interaccion)
        )
        descargar_transitoria.descargar_reporte()
        # Fin acciones generación reporte transitoria
        # todo: actualizar base de datos con INFORME en columna revisión usuario
        # todo: dinamizar la creación y descarga de reporte; crear bucle
        # todo: manejar sub estados internos en la hu mediante json para controlar subactividades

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
