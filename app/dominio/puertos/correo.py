from abc import ABC, abstractmethod

from app.dominio.entidades.correo import Correo
from app.libreria.excepciones import ErrorRemitenteCorreo


class RemitenteCorreo(ABC):
    @abstractmethod
    def enviar(self, correo: Correo) -> None:
        """Envía un correo electrónico con el asunto, cuerpo y adjuntos indicados.

        Args:
            correo (Correo): value object con los datos del correo a enviar.

        Returns:
            None: no retorna ningún valor.
        """
        raise ErrorRemitenteCorreo("Ha ocurrido un error no esperado enviando la notificación")
