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
