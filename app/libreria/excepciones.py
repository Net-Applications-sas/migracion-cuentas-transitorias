"""Excepciones personalizadas del framework.

Separa fallos de infraestructura (SAP, correo) de fallos de reglas
de negocio (ErrorFlujoTrabajo) para que main.py pueda decidir cómo
reaccionar: reintentar, alertar o continuar.
"""


class ErrorRemitenteEWS(Exception):
    """Error al enviar un correo mediante EWS."""


class ErrorRpa(Exception):
    """Excepción base para todos los errores del framework."""


class ErrorConexionSap(ErrorRpa):
    """No se pudo conectar o se perdió la sesión de SAP Logon."""


class ErrorRemitenteCorreo(ErrorRpa):
    """Error al enviar un mensaje usando el remitente de correo."""


class ErrorElementoSapNoEncontrado(ErrorRpa):
    """No se pudo localizar un elemento SAP GUI dentro del tiempo esperado."""

    def __init__(self, id_elemento: str, tiempo_espera: float):
        self.id_elemento = id_elemento
        self.tiempo_espera = tiempo_espera
        super().__init__(
            f"Elemento SAP '{id_elemento}' no encontrado tras {tiempo_espera}s"
        )


class ErrorFlujoTrabajo(ErrorRpa):
    """Fallo de regla de negocio dentro de un flujo de trabajo
    (fallo esperado/manejado, a diferencia de un bug o una caída de infraestructura)."""
