from abc import ABC, abstractmethod

from app.dominio.entidades.correo import Correo
from app.libreria.excepciones import ErrorRemitenteCorreo


class RemitenteCorreo(ABC):
    @abstractmethod
    def enviar(self, correo: Correo) -> None:
        raise ErrorRemitenteCorreo(
            "Ha ocurrido un error no esperado enviando la notificación"
        )
