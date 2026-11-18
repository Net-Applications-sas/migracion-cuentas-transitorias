"""Plantillas de asunto/cuerpo para las notificaciones del RPA.

Mantener y crear el contenido aquí permite que cualquier historia de usuario
reutilice las mismas plantillas sin duplicar texto.
"""

from datetime import datetime
from pathlib import Path

from jinja2 import Template

DIRECTORIO_BASE = Path(__file__).resolve().parent
RUTA_PLANTILLA = DIRECTORIO_BASE / "plantilla.html"


def obtener_html(titulo: str, descripcion: str, estado: str, nombre: str, apodo: str) -> str:
    """Renderiza la plantilla HTML de notificación con los datos del mensaje.

    Args:
        titulo (str): título del correo (asunto).
        descripcion (str): descripción o detalle del estado del proceso.
        estado (str): estado de la ejecución (ej. completado, error).
        nombre (str): nombre del proceso que envía la notificación.
        apodo (str): apodo (nickname) del bot que ejecuta el proceso.

    Returns:
        str: cuerpo del correo en HTML ya renderizado.
    """
    fecha = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

    with RUTA_PLANTILLA.open(encoding="utf-8") as f:
        plantilla: Template = Template(f.read())

    return plantilla.render(
        titulo=titulo,
        descripcion=descripcion,
        proceso=nombre,
        estado=estado,
        bot=apodo,
        fecha_hora=fecha,
    )
