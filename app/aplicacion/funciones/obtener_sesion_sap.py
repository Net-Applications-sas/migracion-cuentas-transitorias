"""Este módulo se encarga de obtener la sesión de sap usando las credenciales preestablecidad en las
configuración del proyecto

Input: configuraciones de la aplicacion
Retorna: objeto COM con la sesión de SAP
"""

from logging import getLogger

from app.aplicacion.funciones.login_sap import LoginSapFuncion
from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.sap import CredencialesSap
from app.infraestructura.erp.sap_gui import SapInteraccionesAdaptador
from app.infraestructura.erp.sap_sesion import SapGuiScriptingAdapter
from app.libreria.reintentos import reintentar

logger = getLogger(__name__)


def obtener_sesion_sap(
    config: ConfiguracionApp, conexion: str, contrasena: str
) -> SapInteraccionesAdaptador:
    """Obtiene la sesión de SAP usando las credenciales preestablecidas en la configuración del
    proyecto.

    Args:
        config (ConfiguracionApp): configuración de la aplicación con las
            credenciales y parámetros de conexión a SAP.
        conexion (str): nombre de la conexión SAP a abrir (corporativo o salud).
        contrasena (str): contraseña del usuario de SAP para la conexión indicada.

    Returns:
        SapInteraccionesAdaptador: adaptador listo para interactuar con la
        sesión de SAP obtenida.
    """

    @reintentar(veces=config.CANTIDAD_INTENTOS, segundos_espera=config.DELAY_BAJO)
    def _intento():
        sap_logon = SapGuiScriptingAdapter(ruta_local_sap=config.EJECUTABLE_SAP)
        credenciales_sap = CredencialesSap(
            conexion, config.root.sap.cliente, config.root.sap.usuario, contrasena
        )
        # Iniciar sesión en SAP usando SAPGUIScripting.
        sesion_sap = LoginSapFuncion(conector=sap_logon).ejecutar(credenciales=credenciales_sap)
        return SapInteraccionesAdaptador(sesion_sap)

    try:
        return _intento()
    except Exception as exc:
        msg = f"Error al obtener la sesión COM de SAP: {exc}"
        logger.error(msg)
        raise exc
