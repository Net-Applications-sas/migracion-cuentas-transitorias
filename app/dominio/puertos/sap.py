from abc import ABC, abstractmethod

from app.dominio.entidades.sap import CredencialesSap, SesionSap


class SapConectorPuerto(ABC):
    @abstractmethod
    def login(self, credenciales: CredencialesSap) -> SesionSap:
        """Intenta ingresar a SAP y devuelve la sesión cuando le permita"""
        raise NotImplementedError

    @abstractmethod
    def logout(self, sesion: SesionSap) -> None:
        raise NotImplementedError


class SapInteraccionesPuerto(ABC):
    @abstractmethod
    def iniciar_transaccion(self, codigo: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def llenar_campo(self, id_campo: str, valor: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def obtener_campo(self, id_campo: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def obtener_elemento(self, id_elemento: str):
        raise NotImplementedError

    @abstractmethod
    def seleccionar_radio(self, id_radio: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def clic(self, id_elemento: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def seleccionar_tab(self, id_tab: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def simular_key(self, vkey: int) -> None:
        raise NotImplementedError

    @abstractmethod
    def obtener_texto_barra_estado(self) -> str:
        raise NotImplementedError
