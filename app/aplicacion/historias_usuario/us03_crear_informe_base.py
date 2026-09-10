import json
import shutil
from collections.abc import Callable
from enum import IntEnum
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
class EstadoInterno(IntEnum):
    COMPLETADO = 1
    PENDIENTE = 0


# Clase principal para la generación del informe general
class GenerarInformeBaseUS14(HistoriaUsuario):
    NOMBRE_INFORME_TRANSITORIA = "TransitoriaConsolidadoBaseInforme_{fecha}.xlsx"
    # El contexto base corresponde a una plantilla para indicar la sub actividad de la HU
    # El contexto general o final debería tener las siguientes sub-actividades:
    # depuracion: {estado: int, ruta: str}
    CONTEXTO_BASE = '{"depuracion": {}}'
    codigo_hu = "HU03"

    def __init__(self, contexto_app: ContextoApp) -> None:
        self._ctx_app = contexto_app
        self._config = contexto_app.configuracion
        self._db = contexto_app.basedatos
        self._esquema = contexto_app.configuracion.root.base_datos.esquema
        self._utilsdb = UtilidadesDB(self._config, self._db)

    # Metódo publico para la generación del informe
    def ejecutar(self) -> None:
        """Activdades que se ejecutan en esta historia de usuario:

        1. Limpieza de archivo reporte descargado temporalmente
        2. Descarga de información usando las transacciones (TX) de SAP y sus diferentes tablas
        2.1 Descarga de información en sap corporativo y sap salud
        3. Alamacenamiento de la información en la base de datos
        4. Lectura de tablas para consolidar información en archivo final
        5. Aplicar nuevas reglas del informe
        5.1 Conexión con macros precreadas Aplicar nuevas reglas del informe
        6. Generación final de informe
        """
        self._id_ticket = self._obtener_id_ticket()
        contexto = self._cargar_contexto()

        sub_actividades: list[tuple[str, Callable[[dict], None]]] = [
            ("depuracion", self._depurar_reporte),
        ]

        try:
            for nombre, accion in sub_actividades:
                self._ejecutar_paso(contexto, nombre, accion)
        except Exception as exc:
            msg = f"Error en la ejecución actividades de HU03. {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc

    # Infraestructura interna de la historia de usuario
    def _obtener_id_ticket(self) -> int:
        ctx_ejecucion = self._ctx_app.ctx_ejecucion
        if ctx_ejecucion is None:
            raise ValueError("No se encontró el contexto de ejecución para el ticket especificado")

        return ctx_ejecucion.id_ticket

    def _cargar_contexto(self) -> dict:
        contexto = self._utilsdb.obtener_contexto_hu(self.codigo_hu, id_ticket=self._id_ticket)
        return json.loads(contexto or self.CONTEXTO_BASE)

    def _ejecutar_paso(self, contexto: dict, nombre: str, accion: Callable[[dict], None]) -> None:
        sub_contexto = contexto.setdefault(nombre, {"estado": EstadoInterno.PENDIENTE})
        if sub_contexto["estado"] == EstadoInterno.COMPLETADO:
            logger.info(f"Paso '{nombre}' ya completado. Se omite su ejecución.")
            return

        reintentar(self._config.CANTIDAD_INTENTOS)(accion)(sub_contexto)
        sub_contexto["estado"] = EstadoInterno.COMPLETADO
        self._utilsdb.actualizar_contexto_hu(self.codigo_hu, self._id_ticket, contexto)

    # Sub actividades de negocio
    def _depurar_reporte(self, contexto: dict) -> None:
        reporte = self._obtener_reporte_transitoria()
        depurador = DepurarReporteTransitoria(reporte, self._nombre_reporte, self._config)
        ruta = depurador.depurar_reporte_transitoria()
        shutil.copy2(ruta, self._config.RUTA_OUTPUT)  # Generar una copia en output
        contexto["ruta"] = str(ruta)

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
