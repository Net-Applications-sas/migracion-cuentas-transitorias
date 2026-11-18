import logging

from win32com.client import CDispatch

from app.dominio.entidades.sap import SesionSap
from app.dominio.puertos.sap import SapInteraccionesPuerto
from app.libreria.excepciones import ErrorElementoSapNoEncontrado

logger = logging.getLogger(__name__)


class SapInteraccionesAdaptador(SapInteraccionesPuerto):
    def __init__(self, sesion: SesionSap) -> None:
        """Inicializa el adaptador de interacciones con SAP."""
        self._sesion: CDispatch = sesion.sesion_com

    def iniciar_transaccion(self, codigo: str) -> None:
        """Inicia una transacción en la sesión SAP activa mediante su código.

        Args:
            codigo (str): código de la transacción SAP (ej. SE16).

        Returns:
            None: no retorna ningún valor.
        """
        self._sesion.StartTransaction(codigo)

    def llenar_campo(self, id_campo: str, valor: str) -> None:
        """Diligencia un campo de la GUI de SAP con el valor indicado.

        Args:
            id_campo (str): identificador del campo dentro del DOM de SAP GUI.
            valor (str): valor que se escribirá en el campo.

        Returns:
            None: no retorna ningún valor.

        Raises:
            ErrorElementoSapNoEncontrado: si el campo no se encuentra en la sesión.
        """
        try:
            self._sesion.findById(id_campo).text = valor
        except Exception as e:
            raise ErrorElementoSapNoEncontrado(id_campo) from e

    def clic(self, id_elemento: str) -> None:
        """Realiza un clic (press) sobre un elemento de la GUI de SAP.

        Args:
            id_elemento (str): identificador del elemento dentro del DOM de SAP GUI.

        Returns:
            None: no retorna ningún valor.

        Raises:
            ErrorElementoSapNoEncontrado: si el elemento no se encuentra en la sesión.
        """
        try:
            self._sesion.findById(id_elemento).press()
        except Exception as e:
            raise ErrorElementoSapNoEncontrado(id_elemento) from e

    def obtener_campo(self, id_campo: str) -> str:
        """Obtiene el texto/contenido actual de un campo de la GUI de SAP.

        Args:
            id_campo (str): identificador del campo dentro del DOM de SAP GUI.

        Returns:
            str: valor actual del campo.
        """
        return self._sesion.findById(id_campo).text

    def obtener_elemento(self, id_elemento: str):
        """Obtiene el elemento COM de la GUI de SAP por su identificador.

        Args:
            id_elemento (str): identificador del elemento dentro del DOM de SAP GUI.

        Returns:
            Any: elemento COM localizado en la sesión de SAP.
        """
        return self._sesion.findById(id_elemento)

    def seleccionar_radio(self, id_radio: str) -> None:
        """Selecciona un botón de opción (radio button) de la GUI de SAP.

        Args:
            id_radio (str): identificador del radio button dentro del DOM de SAP GUI.

        Returns:
            None: no retorna ningún valor.
        """
        self._sesion.findById(id_radio).select()

    def seleccionar_tab(self, id_tab: str) -> None:
        """Selecciona (activa) una pestaña de la GUI de SAP.

        Args:
            id_tab (str): identificador de la pestaña dentro del DOM de SAP GUI.

        Returns:
            None: no retorna ningún valor.
        """
        self._sesion.findById(id_tab).select()

    def simular_key(self, vkey: int) -> None:
        """Simula la pulsación de una tecla virtual en la ventana activa de SAP.

        Args:
            vkey (int): código de la tecla virtual de SAP GUI (ej. 15 para F8).

        Returns:
            None: no retorna ningún valor.
        """
        self._sesion.findById("wnd[0]").sendVKey(vkey)

    def obtener_texto_barra_estado(self) -> str:
        """Obtiene el texto mostrado en la barra de estado de la ventana SAP activa.

        Returns:
            str: texto de la barra de estado (mensajes de éxito, advertencia
            o error de la transacción).
        """
        return self._sesion.findById("wnd[0]/sbar").text
