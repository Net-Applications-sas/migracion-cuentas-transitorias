import logging
import subprocess
import time

import win32com.client
from win32com.client import CDispatch

from app.dominio.entidades.sap import CredencialesSap, SesionSap
from app.dominio.puertos.sap import SapConectorPuerto
from app.libreria.excepciones import ErrorCierreSesionSAP, ErrorInicioSesionSAP
from app.libreria.utils import obtener_proceso, terminar_proceso

logger = logging.getLogger(__name__)


class SapGuiScriptingAdapter(SapConectorPuerto):
    NOMBRE_PROCESO = "saplogon.exe"

    def __init__(self, ruta_local_sap: str, timeout_inicio: int = 15) -> None:
        self._ruta_sap: str = ruta_local_sap
        self._tiempo_espera: int = timeout_inicio
        self._id_sesion: str | None = None
        self._sesion_com: CDispatch | None = None

    def _levantar_sap(self) -> int:
        # Validar si SAP se esta ejecutando y terminar el proceso
        pid = obtener_proceso(nombre=self.NOMBRE_PROCESO)
        logger.info("Estado actual de ejecución de SAP: %s", pid)
        if pid:  # Si se encuentra un proceso SAP con PID se hace un taskkill
            terminar_proceso(pid=pid)

        subprocess.Popen([self._ruta_sap])  # Iniciar el ejecutable de SAP
        tiempo_inicio = time.time()  # Justo al lanzar el ejecutable de SAP
        while time.time() - tiempo_inicio < self._tiempo_espera:
            pid = obtener_proceso(nombre=self.NOMBRE_PROCESO)
            if pid:  # En cada iteración se obtiene el pid proceso.
                time.sleep(1)
                return pid
            time.sleep(0.5)

        raise ErrorInicioSesionSAP(f"SAP Logon no arrancó después: {self._tiempo_espera}s")

    def login(self, credenciales: CredencialesSap) -> SesionSap:
        """Realiza el login en SAP Logon: levanta el proceso, abre la conexión
        indicada, diligencia los campos de credenciales y valida la barra de estado.

        Args:
            credenciales (CredencialesSap): credenciales de conexión a SAP
                (nombre de conexión, cliente, usuario y contraseña).

        Returns:
            SesionSap: sesión activa de SAP con su PID e identificador.

        Raises:
            ErrorInicioSesionSAP: si ya existe una sesión activa, SAP Logon no
                arrancó o la barra de estado reporta un error (MessageType=E).
        """
        if self._id_sesion:
            raise ErrorInicioSesionSAP("Ya existe una sesión SAP activa. Cierre primero")

        # Iniciamos el ejecutable de SAP Logon
        pid = self._levantar_sap()
        sap_gui_auto = win32com.client.GetObject("SAPGUI")
        aplicacion = sap_gui_auto.GetScriptingEngine
        conexion = aplicacion.OpenConnection(credenciales.nombre_conexion, True)
        sesion = conexion.Children(0)

        CAMPOS_LOGIN = {
            "wnd[0]/usr/txtRSYST-MANDT": credenciales.cliente,
            "wnd[0]/usr/txtRSYST-BNAME": credenciales.usuario,
            "wnd[0]/usr/pwdRSYST-BCODE": credenciales.contrasena,
            "wnd[0]/usr/txtRSYST-LANGU": credenciales.lenguaje,
        }

        for campo, valor in CAMPOS_LOGIN.items():
            sesion.findById(campo).text = valor
        sesion.findById("wnd[0]").sendVKey(0)  # Presionar enter
        sesion.findById("wnd[0]").maximize()

        status = sesion.findById("wnd[0]/sbar")
        if status.MessageType == "E":
            raise ErrorInicioSesionSAP(status.Text)

        if sesion:
            self._sesion_com = sesion
            self._id_sesion = str(id(sesion))

        return SesionSap(sesion, sesion or False, pid, self._id_sesion)

    def logout(self, sesion: SesionSap) -> None:
        """Cierra la sesión de SAP activa gestionada por este adaptador.

        Args:
            sesion (SesionSap): sesión que se desea cerrar.

        Returns:
            None: no retorna ningún valor.

        Raises:
            ErrorCierreSesionSAP: si no hay sesión para cerrar o la sesión
                indicada no corresponde a la activa.
        """
        # Obtener la sesion activa reciente
        if not sesion:
            raise ErrorCierreSesionSAP("No se encontró sesión para cerrar")

        if self._id_sesion == sesion.id_sesion and self._sesion_com is not None:
            self._sesion_com.findById("wnd[0]").close()
            self._id_sesion = None
            self._sesion_com = None
        else:
            logger.debug("Error cerrando la sesión de SAP, por valor validar logs")
            raise ErrorCierreSesionSAP("Error cerrando la sesión de SAP")
