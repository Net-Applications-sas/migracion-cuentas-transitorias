"""Plantillas de asunto/cuerpo para las notificaciones del RPA.

Mantener y crear el contenido aquí permite que cualquier historia de usuario
reutilice las mismas plantillas sin
duplicar texto.
"""

from datetime import datetime

from jinja2 import Template


def get_html(titulo: str, descripcion: str, estado: str) -> str:
    fecha = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

    with open("template.html", encoding="utf-8") as f:
        plantilla: Template = Template(f.read())

    # Reemplazar el contenido de la plantilla dinamicamente
    return plantilla.render(
        titulo=titulo,
        descripcion=descripcion,
        proceso="CUENTAS TRANSITORIAS",  # todo: obtener nombre de configuraciones
        estado=estado,
        bot="TOR",  # todo: obtener nickname de configuraciones
        fecha_hora=fecha,
        anio=2026,
    )
