"""Plantillas de asunto/cuerpo para las notificaciones del RPA.

Mantener y crear el contenido aquí permite que cualquier historia de usuario
reutilice las mismas plantillas sin
duplicar texto.
"""

from datetime import datetime
from pathlib import Path

from jinja2 import Template

BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_PATH = BASE_DIR / "template.html"


def get_html(
    titulo: str, descripcion: str, estado: str, nombre: str, apodo: str
) -> str:
    fecha = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

    with TEMPLATE_PATH.open(encoding="utf-8") as f:
        plantilla: Template = Template(f.read())

    # Reemplazar el contenido de la plantilla dinamicamente
    return plantilla.render(
        titulo=titulo,
        descripcion=descripcion,
        proceso=nombre,
        estado=estado,
        bot=apodo,
        fecha_hora=fecha,
        anio=2026,
    )
