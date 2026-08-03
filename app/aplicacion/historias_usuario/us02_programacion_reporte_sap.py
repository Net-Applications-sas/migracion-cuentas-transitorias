from app.aplicacion.funciones.login_sap import LoginSapFuncion
from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.sap import CredencialesSap
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario
from app.infraestructura.erp.sap_gui import SapInteraccionesAdaptador
from app.infraestructura.erp.sap_sesion import SapGuiScriptingAdapter
from app.libreria.reintentos import reintentar

cantidad_intentos = 3  # Se dejan 3 intentos por defecto, pero se reasigna con valor de db


class _CamposReporte:
    CUENTA_MAYOR = "wnd[0]/usr/ctxtSD_SAKNR-LOW"


class ProgramacionReporteSapUS02(HistoriaUsuario):
    codigo_hu = "HU02"

    def __init__(self, config: ConfiguracionApp, id_ticket: str) -> None:
        self._config = config
        self._id_ticket = id_ticket  # Ticket resivido del contexto inicial del asistente digital
        global cantidad_intentos  # Se genera una variable global para configurar intentos
        cantidad_intentos = self._config.CANTIDAD_INTENTOS
        # todo: Generar un ticket asociado a la generación de reportes en SAP

    @reintentar(veces=cantidad_intentos)  # intenta hasta `veces`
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

    def ejecutar(self) -> None:
        sap_interaccion = self._obtener_sesion_sap()  # Retorna el objeto COM con la sesión
        sap_interaccion.iniciar_transaccion(self._config.TRANSACCION_REPORTE)
        sap_interaccion.llenar_campo(_CamposReporte.CUENTA_MAYOR, self._config.CUENTA_MAYOR)

        sap_interaccion.llenar_campo("wnd[0]/usr/ctxtPA_STIDA", "31/07/2026")  # formato: dd.mm.yyyy
        sap_interaccion.llenar_campo("wnd[0]/usr/ctxtPA_VARI", "/JUDITH")
        sap_interaccion.llenar_campo("wnd[0]/usr/ctxtSD_BUKRS-LOW", "COL1")
        sap_interaccion.clic("wnd[0]/tbar[1]/btn[28]")
        sap_interaccion.simular_key(9)  # todo: revisar
        sap_interaccion.clic("wnd[1]/usr/btnDATE_PUSH")
        print()
