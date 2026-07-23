from app.aplicacion.funciones.login_sap import LoginSapFuncion
from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.sap import CredencialesSap, SesionSap
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario
from app.infraestructura.erp.sap_logon import SapGuiScriptingAdapter
from app.libreria.reintentos import reintentar


class ProgramacionReporteSapUS(HistoriaUsuario):
    codigo_hu = "HU02"

    def __init__(self, config: ConfiguracionApp) -> None:
        self._config = config

    @reintentar(veces=5)  # intenta hasta `veces`
    def _obtener_sesion_sap(self) -> SesionSap:
        sap_logon = SapGuiScriptingAdapter(ruta_local_sap=self._config.EJECUTABLE_SAP)
        credenciales_sap = CredencialesSap(
            nombre_conexion=self._config.root.sap.nombre_conexion,
            cliente=self._config.root.sap.cliente,
            usuario=self._config.root.sap.usuario,
            contrasena=self._config.root.sap.contrasena,
        )
        # Iniciar sesión en SAP usando SAPGUIScripting.
        return LoginSapFuncion(conector=sap_logon).ejecutar(credenciales=credenciales_sap)

    def ejecutar(self) -> None:
        sesion_sap = self._obtener_sesion_sap()
        print(sesion_sap)
