"""Custom exceptions.

Distinguishing infrastructure failures (SAP connection/element issues)
from business-rule failures (WorkflowError) lets main.py decide how to
react: retry, alert, or just log and move to the next queue item.
"""


class EWSEmailSenderError(Exception):
    """Error al enviar un correo mediante EWS."""


class RpaError(Exception):
    """Base exception for all framework errors."""


class SapConnectionError(RpaError):
    """SAP Logon session could not be attached to or was lost."""


class EmailSenderError(RpaError):
    """Error while send an message using email sender"""


class SapElementNotFoundError(RpaError):
    """An expected SAP GUI element could not be located in time."""

    def __init__(self, element_id: str, timeout: float):
        self.element_id = element_id
        self.timeout = timeout
        super().__init__(f"SAP element '{element_id}' not found after {timeout}s")


class WorkflowError(RpaError):
    """A business-rule failure inside a workflow (an expected/handled failure,
    as opposed to a bug or an infrastructure outage)."""


class NotImplementError(RpaError):
    """Error de no implementación de algún contrato necesario para la ejecución"""
