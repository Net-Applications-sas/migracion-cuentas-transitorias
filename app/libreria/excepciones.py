"""Excepciones personalizadas del framework.

Separa fallos de infraestructura (SAP, correo) de fallos de reglas
de negocio (ErrorFlujoTrabajo) para que main.py pueda decidir cómo
reaccionar: reintentar, alertar o continuar.
"""


class ErrorRemitenteEWS(Exception):
    """Error al enviar un correo mediante EWS."""


class ErrorRpa(Exception):
    """Excepción base para todos los errores del framework."""


class ErrorInicioSesionSAP(ErrorRpa):
    """Error durante la interacción de inicio de sesión en SAP"""


class ErrorCierreSesionSAP(ErrorRpa):
    """Error durante la interacción y cierre de sesión en SAP"""


class ErrorInsumoNoEncontrado(ErrorRpa):
    def __init__(self, insumo: str) -> None:
        super().__init__(
            f"""El siguiente insumo '{insumo}' no fue encontrado por favor valide existencia en la 
            ruta indicada para ejecutar nuevamente"""
        )


class ErrorReporteTransitoriaCancelado(ErrorInsumoNoEncontrado):
    def __init__(self, msg: str) -> None:
        super().__init__(
            f"""El reporte de transitoria ha sido cancelado, se procede a una nueva descarga de 
            este mismo. Detalles %s {msg}"""
        )


class ErrorReporteTransitoriaNoEncontrado(ErrorInsumoNoEncontrado):
    def __init__(self, msg: str) -> None:
        super().__init__(
            f"""El reporte de transitoria no ha sido encontrado en la ruta local, se procede a una 
            nueva descarga de este mismo. Detalles %s {msg}"""
        )


class ErrorHojasFaltanteEnArchivoInsumo(ErrorRpa):
    def __init__(self, insumo: str, hojas: list[str]) -> None:
        hojas_faltantes = ", ".join(hojas)
        super().__init__(
            f"""Las siguientes hojas [{hojas_faltantes}], no se encuentran presentes en el archivo 
            insumo {insumo}"""
        )


class ErrorConexionSap(ErrorRpa):
    """No se pudo conectar o se perdió la sesión de SAP Logon."""


class ErrorRemitenteCorreo(ErrorRpa):
    """Error al enviar un mensaje usando el remitente de correo."""


class ErrorElementoSapNoEncontrado(ErrorRpa):
    """No se pudo localizar un elemento SAP GUI dentro del tiempo esperado."""

    def __init__(self, id_elemento: str):
        self.id_elemento = id_elemento
        super().__init__(f"Elemento SAP '{id_elemento}' no encontrado en el DOM principal")


class ErrorFlujoTrabajo(ErrorRpa):
    """Fallo de regla de negocio dentro de un flujo de trabajo
    (fallo esperado/manejado, a diferencia de un bug o una caída de infraestructura)."""


class ErrorCargueInsumo(ErrorRpa):
    """docstring for ErrorCargueInsumo."""

    def __init__(self, tabla: str, detalle: str = ""):
        super().__init__(f"Error al cargar el insumo en la tabla '{tabla}': {detalle}")


class CalendarioIncompletoError(Exception):
    pass
