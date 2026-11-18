from app.dominio.entidades.sap import CredencialesSap, SesionSap
from app.dominio.puertos.sap import SapConectorPuerto


class LoginSapFuncion:
    def __init__(self, conector: SapConectorPuerto) -> None:
        self._conector = conector

    def ejecutar(self, credenciales: CredencialesSap) -> SesionSap:
        """Realiza el login en SAP validando las credenciales recibidas.

        Args:
            credenciales (CredencialesSap): credenciales de conexión a SAP
                (nombre de conexión, cliente, usuario y contraseña).

        Returns:
            SesionSap: sesión de SAP activa si el login fue exitoso.

        Raises:
            ValueError: si el usuario o la contraseña no cumplen con lo requerido.
            ConnectionError: si no se pudo conectar o hacer login en SAP.
        """
        if not credenciales.usuario or not credenciales.contrasena:
            raise ValueError("El usuario de SAP o la contraseña no cumple con lo requerido")

        sesion = self._conector.login(credenciales)
        if not sesion.esta_conectado:
            raise ConnectionError("No se pudo conectar o hacer login en SAP")

        return sesion
