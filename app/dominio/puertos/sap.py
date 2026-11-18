from abc import ABC, abstractmethod

from app.dominio.entidades.sap import CredencialesSap, SesionSap


class SapConectorPuerto(ABC):
    @abstractmethod
    def login(self, credenciales: CredencialesSap) -> SesionSap:
        """Intenta ingresar a SAP y devuelve la sesión cuando le permita.

        Args:
            credenciales (CredencialesSap): credenciales de conexión a SAP
                (nombre de conexión, cliente, usuario y contraseña).

        Returns:
            SesionSap: sesión activa de SAP tras el login exitoso.
        """
        raise NotImplementedError

    @abstractmethod
    def logout(self, sesion: SesionSap) -> None:
        """Cierra la sesión de SAP indicada.

        Args:
            sesion (SesionSap): sesión activa que se desea cerrar.

        Returns:
            None: no retorna ningún valor.
        """
        raise NotImplementedError


class SapInteraccionesPuerto(ABC):
    @abstractmethod
    def iniciar_transaccion(self, codigo: str) -> None:
        """Inicia una transacción en la sesión SAP activa mediante su código.

        Args:
            codigo (str): código de la transacción SAP (ej. SE16).

        Returns:
            None: no retorna ningún valor.
        """
        raise NotImplementedError

    @abstractmethod
    def llenar_campo(self, id_campo: str, valor: str) -> None:
        """Diligencia un campo de la GUI de SAP con el valor indicado.

        Args:
            id_campo (str): identificador del campo dentro del DOM de SAP GUI.
            valor (str): valor que se escribirá en el campo.

        Returns:
            None: no retorna ningún valor.
        """
        raise NotImplementedError

    @abstractmethod
    def obtener_campo(self, id_campo: str) -> str:
        """Obtiene el valor (texto) de un campo de la GUI de SAP.

        Args:
            id_campo (str): identificador del campo dentro del DOM de SAP GUI.

        Returns:
            str: valor actual del campo.
        """
        raise NotImplementedError

    @abstractmethod
    def obtener_elemento(self, id_elemento: str):
        """Obtiene el elemento COM de la GUI de SAP por su identificador.

        Args:
            id_elemento (str): identificador del elemento dentro del DOM de SAP GUI.

        Returns:
            Any: elemento COM localizado en la sesión de SAP.
        """
        raise NotImplementedError

    @abstractmethod
    def seleccionar_radio(self, id_radio: str) -> None:
        """Selecciona un botón de opción (radio button) de la GUI de SAP.

        Args:
            id_radio (str): identificador del radio button dentro del DOM de SAP GUI.

        Returns:
            None: no retorna ningún valor.
        """
        raise NotImplementedError

    @abstractmethod
    def clic(self, id_elemento: str) -> None:
        """Realiza un clic sobre un elemento de la GUI de SAP.

        Args:
            id_elemento (str): identificador del elemento dentro del DOM de SAP GUI.

        Returns:
            None: no retorna ningún valor.
        """
        raise NotImplementedError

    @abstractmethod
    def seleccionar_tab(self, id_tab: str) -> None:
        """Selecciona (activa) una pestaña de la GUI de SAP.

        Args:
            id_tab (str): identificador de la pestaña dentro del DOM de SAP GUI.

        Returns:
            None: no retorna ningún valor.
        """
        raise NotImplementedError

    @abstractmethod
    def simular_key(self, vkey: int) -> None:
        """Simula la pulsación de una tecla en la ventana activa de SAP.

        Args:
            vkey (int): código de la tecla virtual de SAP GUI (ej. 15 para F8).

        Returns:
            None: no retorna ningún valor.
        """
        raise NotImplementedError

    @abstractmethod
    def obtener_texto_barra_estado(self) -> str:
        """Obtiene el texto de la barra de estado de la ventana SAP activa.

        Returns:
            str: texto mostrado en la barra de estado (incluye mensajes de
            éxito, advertencia o error de la transacción).
        """
        raise NotImplementedError
