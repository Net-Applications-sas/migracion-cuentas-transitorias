from logging import getLogger

from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario

logger = getLogger(__name__)

# Configuración de constantes y variables locales


# Clase principal para la generación del informe general
class GenerarInformeBaseUS14(HistoriaUsuario):
    codigo_hu = "HU14"

    def __init__(self, contexto_app: ContextoApp) -> None:
        self._ctx_ejecucion = contexto_app.ctx_ejecucion
        self._config = contexto_app.configuracion
        self._db = contexto_app.basedatos

    # Metódo publico para la generación del informe
    def ejecutar(self) -> None:
        if self._ctx_ejecucion is None:
            raise ValueError("No se encontró el contexto de ejecución para el ticket especificado")

        self.id_ticket = self._ctx_ejecucion.id_ticket

        # 1. Limpieza de archivo reporte descargado temporalmente
        # 2. Limpieza y actualización en la base de datos
        # 3. Subir archivo a el FTP
        # 4. Programación y/o generación de informe general
        #   4.1. Programación de reporte en SAP
        #   4.2. Esperar a que el reporte se generé
        # 5. Cargar el informe de transitorio en la base de datos
        #   5.1. Descargar informe de FTP a ruta local
        #   5.2. Actualizar tablas en la base de datos
        return

    # Sub-metodos que realizan actividades relacionadas a la generación del informe general
