"""Esta historia de usuario mayormente esta encargada de realizar el cargue
de insumos hacía la base de datos, se asegura que todo este actualizado
para la ejecución del asistente ditital. En caso de no estarlo se debe reportar
a los usuarios interesados.

# todo: validar las tablas que se requieren actualizar en la base de datos
# CALENDARIO CIERRE, ORG COMPRAS, CTRO LOGISTICO, GERENCIA, DIVISIONES,
# USER HIPOCONSUMO, CORREOS, ASIGNACION
# todo: actualizar las que se toman del excel de insumo (usar truncate)
# todo: actualizar las que se toman directamente desde SAP (usar truncate)
"""

from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario


class CargueInsumosDBUS(HistoriaUsuario):
    """docstring for CargueInsumosDBUSH."""

    def __init__(self): ...

    def ejecutar(self) -> None:
        return None
