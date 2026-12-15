"""
Historia de usuario encargada de generar las compensaciones de los registros que suman un valor 0.
Extiende de la interfaz Historia de Usuario para poder heredar acciones y su respectiva ejecución.
"""

import json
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
    def ruta_estandar(self) -> Path:
        return self._ruta_temporales / f"compensaciones-{self._marca_temporal}.txt"

    @property
    def ruta_posiciones(self) -> Path:
        return self._ruta_temporales / f"compensaciones-mas-posiciones-{self._marca_temporal}.txt"

    def ejecutar(self) -> None:
        self.id_ticket = self._obtener_id_ticket(self._ctx_app)
        self.contexto_local = json.loads(self.get_contexto_local())

        planos = self._planos_generados()
        if planos is None:
            planos = self._generar_planos()

        if not planos:
            logger.info("No hay archivos de compensaciones para cargar")
            return

        # Actividades principales: realizar compensaciones
        self._orquestar_compensaciones(planos)

    def _obtener_id_ticket(self, ctx_app: ContextoApp) -> int:
        ctx_ejecucion = ctx_app.ctx_ejecucion
        if ctx_ejecucion is None:
            raise ValueError("No se encontró el contexto de ejecución para el ticket especificado")

        return ctx_ejecucion.id_ticket

    def _planos_generados(self) -> list[Path] | None:
        if not self.contexto_local.setdefault("generacion_completa", False):
            logger.warning("No se han generado todos los archivos planos de compensaciones")
            return None

        procesados = [Path(ruta) for ruta in self.contexto_local.get("procesados", [])]
        if not all(p.exists() for p in procesados):
            logger.warning("No se han generado todos los archivos planos de compensaciones")
            return None

        logger.info("Todos los planos de compensaciones han sido generados: %s", procesados)
        return procesados

    def _generar_planos(self) -> list[Path]:
        contexto_previo: dict[str, Any] = json.loads(self.get_contexto_previo())
        ruta = contexto_previo.get("depuracion", {}).get("ruta", "")

        # Se valida `ruta` explícitamente: Path("") apunta al directorio actual y siempre existe
        if not ruta or not Path(ruta).exists():
            raise ValueError("No se encontró el archivo transitoria para generar compensaciones")

        archivos = [p for p in self.contexto_local.setdefault("procesados", []) if Path(p).exists()]
        # Genera los archivos planos de compensaciones para los registros
        ceros = ValoresCero(ruta_archivo=ruta, config=self._config)

        for file in ceros.generar_planos(archivos, (self.ruta_estandar, self.ruta_posiciones)):
            archivos.append(file)
            self.contexto_local.update({"procesados": archivos})
            self._actualizar_contexto_local()  # Actualiza el contexto en la base de datos

        self.contexto_local.update({"generacion_completa": True})
        self._actualizar_contexto_local()  # Actualiza el contexto en la base de datos
        return [Path(p) for p in archivos]

    def _orquestar_compensaciones(self, planos: list[Path]) -> None:
        # Se define fuera del intento para que un reintento no vuelva a cargar en SAP
        # los archivos que ya se procesaron en el intento anterior.
        # Las rutas se guardan como texto para poder compararlas y serializarlas en el contexto.
        planos_procesados: list[str] = self.contexto_local.setdefault("planos", [])

        @reintentar(veces=self._config.CANTIDAD_INTENTOS, segundos_espera=self._config.DELAY_BAJO)
        def _intento() -> list[str]:
            # Por cada reintento se debe crear una nueva sesión SAP, la anterior puede expirar.
            sap_interaccion = obtener_sesion_sap(
                config=self._config,
                conexion=self._config.root.sap.conexion_corporativo,
                contrasena=self._config.root.sap.contrasena_corporativo,
            )
            cargar = CargarCompensacionesSAP(sap=sap_interaccion, config=self._config)
            ejecutar = EjecutarCompensaciones(sap=sap_interaccion, config=self._config)

            for ruta in planos:
                if ruta is None or not ruta.exists():
                    logger.warning("No se encontró el archivo de compensaciones: %s", ruta)
                    continue

                ## Creación nombre del fichero plano
                ruta_sap = f"{self._config.PREFIJO_FICHERO}/{Path(ruta).name}"

                if str(ruta_sap) in planos_procesados:
                    logger.info("El archivo de compensaciones ya fue procesado: %s", ruta)
                    continue

                # Carga el archivo en SAP
                cargar.cargar_compensacion(str(ruta), ruta_destino=str(ruta_sap))
                resultado = ejecutar.ejecutar_compensacion(ruta_sap=str(ruta_sap))
                planos_procesados.append(ruta_sap)
                self.contexto_local.update({"planos": planos_procesados})
                self._actualizar_contexto_local()  # Actualiza el contexto en la base de datos
                # Se realiza una notificación por cada resultado obtenido de las compensaciones
                self._notificar_resultados(resultados=resultado)

            return planos_procesados

        try:
            logger.info("Procesando archivos de compensaciones: %s", planos_procesados)
            planos_procesados = _intento()  # Se realiza el cargue de compensaciones en SAP
            logger.info("Archivos de compensaciones procesados: %s", planos_procesados)
        except Exception as exc:
            logger.error("Error al realizar el cargue de compensaciones en SAP: %s", exc)
            raise

    def _notificar_resultados(self, resultados: dict) -> None:
        errores = resultados.get("errores", "")
        registros = resultados.get("registros", "")
        ruta_reporte_generado = resultados.get("archivo", "")

        try:
            logger.info("Notificando resultados de la ejecución de compensaciones: %s", resultados)
            self._notificador.notificar(
                asunto=self._config.ASUNTO_COMPENSACIONES,
                detalles=(
                    self._config.MSG_COMPENSACIONES.format(
                        errores=errores, registros=registros, ruta_reporte=ruta_reporte_generado
                    )
                ),
                estado="pendiente",
                adjuntos=[r for r in (ruta_reporte_generado,) if r and Path(r).exists()],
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
        id_ticket=2124,
        parametros_reporte=ParametrosReporte(
            tipo=TipoReporte.BASE,
            fecha=datetime.now(),
            generar_extemporaneo=False,
            fecha_extemporaneo=None,
        ),
    )
    CompensacionesValorCeroUS06(contexto_app).ejecutar()
