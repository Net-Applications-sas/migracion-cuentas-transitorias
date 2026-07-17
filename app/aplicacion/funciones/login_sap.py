from app.dominio.entidades.sap import CredencialesSap, SesionSap
from app.dominio.puertos.sap import SapConectorPuerto


class LoginSapFuncion:
    def __init__(self, conector: SapConectorPuerto) -> None:
        self._conector = conector

    def ejecutar(self, credenciales: CredencialesSap) -> SesionSap:
        if not credenciales.usuario or not credenciales.contrasena:
            raise ValueError(
                "El usuario de SAP o la contraseña no cumple con lo requerido"
            )

        sesion = self._conector.login(credenciales)
        if not sesion.esta_conectado:
            raise ConnectionError("No se pudo conectar o hacer login en SAP")

        return sesion
