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

    def check_opcion(self, id_elemento: str) -> None:
        """Marca (check) una opción de la GUI de SAP."""
        self._sesion.findById(id_elemento).selected = True

    def boton_barra_herramientas(self, id_barra: str, id_boton: str, id_opcion: str) -> None:
        """Realiza un clic en un botón de la barra de herramientas de SAP y selecciona una opción
        del menú contextual."""
        self._sesion.findById(id_barra).pressToolbarContextButton(id_boton)
        self._sesion.findById(id_barra).selectContextMenuItem(id_opcion)

    def activar_elemento_tabla(self, id_tabla: str, nombre_elemento: str) -> None:
        """Activa un elemento específico dentro de una tabla de la GUI de SAP.

        Args:
            id_tabla (str): identificador de la tabla dentro del DOM de SAP GUI.
            nombre_elemento (str): nombre del elemento a activar dentro de la tabla.

        Returns:
            None: no retorna ningún valor.
        """
        self._sesion.findById(id_tabla).currentCellColumn = nombre_elemento

    def doble_clic_tabla(self, id_tabla: str) -> None:
        """Realiza un doble clic sobre el elemento activo de la tabla de SAP.

        Args:
            id_tabla (str): identificador de la tabla dentro del DOM de SAP GUI.

        Returns:
            None: no retorna ningún valor.
        """
        self._sesion.findById(id_tabla).doubleClickCurrentCell()

    def elemento_tabla(self, id_tabla: str, fila: int, columna: str) -> str:
        """Obtiene el valor de una celda específica en una tabla de la GUI de SAP.

        Args:
            id_tabla (str): identificador de la tabla dentro del DOM de SAP GUI.
            fila (int): índice de la fila (0-indexed).
            columna (str): nombre o índice de la columna.

        Returns:
            str: valor contenido en la celda especificada.
        """
        tabla = self._sesion.findById(id_tabla)
        return tabla.GetCellValue(fila, columna)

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
