from app.aplicacion.funciones.login_sap import LoginSapFuncion
from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.sap import CredencialesSap, SesionSap
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario
from app.infraestructura.erp.sap_logon import SapGuiScriptingAdapter
from app.libreria.reintentos import reintentar


class ProgramacionReporteSapUS(HistoriaUsuario):
    codigo_hu = "HU02"

    def __init__(self, config: ConfiguracionApp) -> None:
        self._config = config.root

    @reintentar(veces=5)  # intenta hasta `veces`
    def _obtener_sesion_sap(self) -> SesionSap:
        # Iniciar sesión en SAP.
        sap_logon = SapGuiScriptingAdapter(
            # todo: dinamizar la ruta del ejecutable de sap
            # todo: unir los dos contexto de configuración de la aplicación
            ruta_local_sap=r"C:\Program Files (x86)\SAP\FrontEnd\SapGui\saplogon.exe",
        )
        credenciales_sap = CredencialesSap(
            nombre_conexion=self._config.sap.nombre_conexion,
            cliente=self._config.sap.cliente,
            usuario=self._config.sap.usuario,
            contrasena=self._config.sap.contrasena,
        )
        return LoginSapFuncion(conector=sap_logon).ejecutar(credenciales=credenciales_sap)

    def ejecutar(self) -> None:
        sesion_sap = self._obtener_sesion_sap()
        print(sesion_sap)
