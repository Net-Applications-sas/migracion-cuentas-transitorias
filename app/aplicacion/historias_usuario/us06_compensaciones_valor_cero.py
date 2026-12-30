"""
Historia de usuario encargada de generar las compensaciones de los registros que suman un valor 0.
Extiende de la interfaz Historia de Usuario para poder heredar acciones y su respectiva ejecución.
"""

import json
import shutil
from datetime import datetime
from logging import getLogger
from pathlib import Path
from typing import Any

from app.aplicacion.funciones.cargar_compensaciones_sap import CargarCompensacionesSAP
from app.aplicacion.funciones.ejecutar_compensaciones import EjecutarCompensaciones
from app.aplicacion.funciones.obtener_sesion_sap import obtener_sesion_sap
from app.aplicacion.funciones.obtener_valores_cero import ValoresCero
from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.interfaces.us import HistoriaUsuario
from app.libreria.excepciones import ErrorRpa
from app.libreria.reintentos import reintentar

logger = getLogger(__name__)


# Historia de usuario que genera el archivo depurado (transitoria) usado como insumo
CODIGO_HU_DEPURACION = "HU03"


class CompensacionesValorCeroUS06(HistoriaUsuario):
    codigo_hu = "HU06"

    def __init__(self, ctx_app: ContextoApp) -> None:
        self._db, self._config = ctx_app.basedatos, ctx_app.configuracion
        self._esquema = ctx_app.configuracion.root.base_datos.esquema
        self._utilsb = UtilidadesDB(self._config, self._db)
        self._notificador = ctx_app.notificador
        self._ctx_app = ctx_app

        # Generadas por constructor
        self._ruta_temporales = Path(self._config.FOLDER_LOCAL) / self._config.RUTA_TEMPORALES
        self._marca_temporal = datetime.now().strftime("%d%m%Y")

    def get_contexto_previo(self) -> str:
        return self._utilsb.obtener_contexto_hu(CODIGO_HU_DEPURACION, self.id_ticket) or "{}"

    def get_contexto_local(self) -> str:
        ctx = self._utilsb.obtener_contexto_hu(self.codigo_hu, self.id_ticket)
        return ctx or "{}"

    @property
    def ruta_plano(self) -> Path:
        return self._ruta_temporales / f"compensaciones_{self._marca_temporal}.txt"

    def ejecutar(self) -> None:
        # Validar si se debe ejecutar la historia de usuario según el contexto de ejecución
        if self._ctx_app.ctx_ejecucion is None:
            logger.info("No se encontró contexto ejecución historia de usuario %s", self.codigo_hu)
            raise ValueError("No se encontró contexto de ejecución para la historia de usuario")

        if not self._ctx_app.ctx_ejecucion.ejecutar_compensaciones:
            msg = "No se ejecutará la historia de usuario %s según el contexto de ejecución"
            logger.info(msg, self.codigo_hu)
            return

        self.id_ticket = self._obtener_id_ticket(self._ctx_app)
        self.contexto_local = json.loads(self.get_contexto_local())

        contexto_previo: dict[str, Any] = json.loads(self.get_contexto_previo())
        self.ruta_original = contexto_previo.get("depuracion", {}).get("ruta", "")

        ruta_archivo_plano = self._validar_generacion_plano()
        if ruta_archivo_plano is None:
            ruta_archivo_plano = self._generar_planos()
            # Reemplaza el archivo de salida en la ruta, después de validar las valores a compensar
            shutil.copy2(src=self.ruta_original, dst=self._config.RUTA_OUTPUT)  # Con metadados

        if not ruta_archivo_plano:
            logger.info("No hay archivos de compensaciones para cargar")
            return

        # Actividades principales: realizar compensaciones
        self._orquestar_compensaciones(ruta_archivo_plano)

    def _obtener_id_ticket(self, ctx_app: ContextoApp) -> int:
        ctx_ejecucion = ctx_app.ctx_ejecucion
        if ctx_ejecucion is None:
            raise ValueError("No se encontró el contexto de ejecución para el ticket especificado")

        return ctx_ejecucion.id_ticket

    def _validar_generacion_plano(self) -> Path | None:
        if not self.contexto_local.setdefault("generacion_plano", False):
            logger.warning("No se han generado todos los archivos planos de compensaciones")
            return None

        ruta = self.contexto_local.setdefault("ruta_plano", self.ruta_plano)
        ruta = Path(ruta) if isinstance(ruta, str) else ruta

        if not ruta.exists():
            logger.warning("No se han generado el archivo plano para realizar las compensaciones")
            return None

        return ruta

    def _generar_planos(self) -> Path:
        # Se valida `ruta` explícitamente: Path("") apunta al directorio actual y siempre existe
        if not self.ruta_original or not Path(self.ruta_original).exists():
            raise ValueError("No se encontró el archivo transitoria para generar compensaciones")

        # Genera los archivos planos de compensaciones para los registros
        ceros = ValoresCero(ruta_archivo=self.ruta_original, config=self._config)
        ceros.generar_planos(self.ruta_plano)

        self.contexto_local.update({"generacion_plano": True, "ruta_plano": str(self.ruta_plano)})
        self._actualizar_contexto_local()  # Actualiza el contexto en la base de datos
        return self.ruta_plano

    def _orquestar_compensaciones(self, ruta_plano: Path) -> None:
        # Se define fuera del intento para que un reintento no vuelva a cargar en SAP
        # los archivos que ya se procesaron en el intento anterior.
        # Las rutas se guardan como texto para poder compararlas y serializarlas en el contexto.

        @reintentar(veces=self._config.CANTIDAD_INTENTOS, segundos_espera=self._config.DELAY_BAJO)
        def intento(ruta_plano: Path) -> None:
            # Por cada reintento se debe crear una nueva sesión SAP, la anterior puede expirar.
            sap_interaccion = obtener_sesion_sap(
                config=self._config,
                conexion=self._config.root.sap.conexion_corporativo,
                contrasena=self._config.root.sap.contrasena_corporativo,
            )
            cargar = CargarCompensacionesSAP(sap=sap_interaccion, config=self._config)
            ejecutar = EjecutarCompensaciones(sap=sap_interaccion, config=self._config)

            if ruta_plano is None or not ruta_plano.exists():
                msg = f"No se encontró el archivo plano de compensaciones: {ruta_plano}"
                logger.warning(msg)
                raise ErrorRpa(msg)

            ruta_sap = f"{self._config.PREFIJO_FICHERO}/{Path(ruta_plano).name}"

            cargar.cargar_compensacion(str(ruta_plano), ruta_destino=str(ruta_sap))
            resultado = ejecutar.ejecutar_compensacion(ruta_sap=str(ruta_sap))

            self.contexto_local.update({"ruta_sap": ruta_sap, "resultado": resultado})
            self._actualizar_contexto_local()  # Actualiza el contexto en la base de datos
            self._notificar_resultados(resultados=resultado)

        try:
            logger.info("Procesando archivo de compensacion en SAP: %s", ruta_plano)
            intento(ruta_plano)  # Se realiza el cargue de compensaciones en SAP
            logger.info("Archivo de compensacion procesado correctamente en SAP: %s", ruta_plano)
        except Exception as exc:
            logger.error("Error al realizar el cargue de compensaciones en SAP: %s", exc)
            raise

    def _notificar_resultados(self, resultados: dict) -> None:
        adjuntos = [resultados.get("archivo", ""), self.ruta_original]

        try:
            logger.info("Notificando resultados de la ejecución de compensaciones: %s", resultados)
            self._notificador.notificar(
                asunto=self._config.ASUNTO_COMPENSACIONES,
                detalles=(
                    self._config.MSG_COMPENSACIONES.format(
                        errores=resultados.get("errores", "no-hay-errores"),
                        registros=resultados.get("registros", "no-hay-registros"),
                    )
                ),
                estado="pendiente",
                adjuntos=[f for f in adjuntos if Path(f).exists()],
            )
            logger.info("Notificación resultados de ejecución compensaciones enviada correctamente")
        except Exception as exc:
            # Si la notificación falla, no se interrumpe la ejecución de la historia de usuario
            msg = f"Error al notificar los resultados de la ejecución de compensaciones: {exc}"
            logger.error(msg)

    def _actualizar_contexto_local(self) -> None:
        """Actualiza el contexto local de la historia de usuario con los datos actuales."""
        self._utilsb.actualizar_contexto_hu(
            cod_hu=self.codigo_hu,
            id_ticket=self.id_ticket,
            nuevo_contexto=self.contexto_local,
        )


# Genera el código para realizar una ejecución unitaria
if __name__ == "__main__":
    # todo: eliminar al pasar a producción. Solo para pruebas locales
    from app.aplicacion.arranque import ArranqueBot
    from app.dominio.entidades.contexto import ContextoEjecucion, ParametrosReporte, TipoReporte

    contexto_app = ArranqueBot.arranque()
    contexto_app.ctx_ejecucion = ContextoEjecucion(
        [CompensacionesValorCeroUS06.codigo_hu],
        id_ticket=2129,
        parametros_reporte=ParametrosReporte(
            tipo=TipoReporte.BASE,
            fecha=datetime.now(),
            generar_extemporaneo=False,
            fecha_extemporaneo=None,
        ),
    )
    CompensacionesValorCeroUS06(contexto_app).ejecutar()
