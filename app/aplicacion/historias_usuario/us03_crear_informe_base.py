import json
import shutil
from logging import getLogger
from pathlib import Path

from app.aplicacion.funciones.depurar_reporte_transitoria import DepurarReporteTransitoria
from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario
from app.libreria.excepciones import ErrorRpa
from app.libreria.reintentos import reintentar

logger = getLogger(__name__)

# Configuración de constantes y variables locales


# Clase principal para la generación del informe general
class GenerarInformeBaseUS14(HistoriaUsuario):
    NOMBRE_INFORME_TRANSITORIA = "TransitoriaConsolidadoBaseInforme_{fecha}.xlsx"
    CONTEXTO_BASE = '{"depuracion": {"estado": 0, "ruta": ""}}'
    codigo_hu = "HU14"

    def __init__(self, contexto_app: ContextoApp) -> None:
        self._ctx_app = contexto_app
        self._config = contexto_app.configuracion
        self._db = contexto_app.basedatos
        self._esquema = contexto_app.configuracion.root.base_datos.esquema
        self._utilsdb = UtilidadesDB(self._config, self._db)

    # Metódo publico para la generación del informe
    def ejecutar(self) -> None:
        if self._ctx_app.ctx_ejecucion is None:
            raise ValueError("No se encontró el contexto de ejecución para el ticket especificado")

        self._id_ticket = self._ctx_app.ctx_ejecucion.id_ticket

        # 1. Limpieza de archivo reporte descargado temporalmente
        reporte = self._obtener_reporte_transitoria()
        depurar_reporte = DepurarReporteTransitoria(reporte, self._nombre_reporte, self._config)

        # 2. Descarga de información usando las transacciones (TX) de SAP y sus diferentes tablas
        # 2.1 Descarga de información en sap corporativo y sap salud
        # 3. Alamacenamiento de la información en la base de datos
        # 4. Lectura de tablas para consolidar información en archivo final
        # 5. Aplicar nuevas reglas del informe
        # 5.1 Conexión con macros precreadas Aplicar nuevas reglas del informe
        # 6. Generación final de informe

        # Obtener el contexto de la historia de usuario
        resultado = self._utilsdb.obtener_contexto_hu(self.codigo_hu, id_ticket=self._id_ticket)
        contexto = resultado if resultado else self.CONTEXTO_BASE
        contexto_dict = json.loads(contexto)

        @reintentar(self._config.CANTIDAD_INTENTOS)
        def _intento() -> None:
            if contexto_dict["depuracion"]["estado"] == 0:
                ruta = depurar_reporte.depurar_reporte_transitoria()
                shutil.copy2(ruta, self._config.RUTA_OUTPUT)  # Generar una copia en output
                contexto_dict["depuracion"]["ruta"] = str(ruta)
                contexto_dict["depuracion"]["estado"] = 1

        try:  # Ejecución de sub-función con actividades principalesa
            _intento()
        except Exception as exc:
            msg = f"Error en la ejecución actividades de HU14. {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc
        finally:  # Actualización de contexto independientemente del resultado de ejecución
            self._utilsdb.actualizar_contexto_hu(self.codigo_hu, self._id_ticket, contexto_dict)

    # Sub-metodos que realizan actividades relacionadas a la generación del informe general
    def _obtener_reporte_transitoria(self) -> Path:
        contexto = self._utilsdb.obtener_contexto_hu(cod_hu="HU02", id_ticket=self._id_ticket)
        if contexto is None:
            raise ErrorRpa("El contexto de la HU02 no puede ser None durante ejecución de HU14")

        contexto_dict = json.loads(contexto)
        return Path(contexto_dict["ruta"])

    @property
    def _nombre_reporte(self) -> str:
        fecha_reporte = self._utilsdb._consultar_fecha_programacion(id_ticket=self._id_ticket)
        return self.NOMBRE_INFORME_TRANSITORIA.format(fecha=fecha_reporte.strftime("%d%m%Y"))
