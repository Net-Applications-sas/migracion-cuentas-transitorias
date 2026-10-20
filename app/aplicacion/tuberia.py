"""Ejecuta una lista de historias de usuario en orden, notificando inicio, errores y
fin del proceso completo."""

import logging
import time
from pathlib import Path

from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.interfaces.us import HistoriaUsuario
from app.libreria.configuracion_logging import obtener_ruta_log

logger = logging.getLogger(__name__)


class Tuberia:
    def __init__(self, hus_ejecutar: list[HistoriaUsuario], ctx_app: ContextoApp) -> None:
        self._historias_usuario = hus_ejecutar
        self._config = ctx_app.configuracion
        self._notificador = ctx_app.notificador
        self._ctx_app = ctx_app
        self._base_datos = ctx_app.basedatos
        self._esquema = ctx_app.configuracion.root.base_datos.esquema
        self._utilsdb = UtilidadesDB(self._config, self._base_datos)

    def ejecutar(self) -> int:
        inicio = time.time()  # Necesario para calcular el tiempo total de ejecución y registrarlo

        logger.info(self._config.root.logs.mensaje_inicio)
        logger.info("HU recibidas: %d", len(self._historias_usuario))

        self._notificador.notificar(
            asunto=str(self._config.NOTIFICACION_INICIO),
            detalles=(
                """El proceso RPA ha iniciado correctamente. Durante la ejecución,
                se informará el estado del proceso, incluyendo su finalización o
                cualquier error que pueda presentarse."""
            ),
            estado="pendiente",
        )

        codigo_salida = 0
        for hu in self._historias_usuario:
            try:
                # Se consulta ctx_ejecucion en cada iteración, directamente desde ctx_app,
                # así siempre se ve la versión más reciente (después de que HU00 la asigne)
                # Solo ejecuta las historias de usuario que estan activas
                # En el caso de la HU00; siempre se debe ejecutar
                ctx_ejecucion = self._ctx_app.ctx_ejecucion
                hu_activas = ctx_ejecucion.historias_activas if ctx_ejecucion else []
                es_hu00 = hu.codigo_hu == "HU00"
                debe_ejecutar = es_hu00 or hu.codigo_hu in hu_activas

                if not debe_ejecutar:
                    logger.info("HU omitida por configuración | codigo=%s", hu.codigo_hu)
                    continue

                logger.info("Inicio ejecución HU | codigo=%s | nombre=%s", hu.codigo_hu, hu.nombre)
                hu.ejecutar()
                logger.info("Fin ejecución HU | codigo=%s | nombre=%s", hu.codigo_hu, hu.nombre)

                if hu.codigo_hu != "HU00" and ctx_ejecucion is not None:
                    self._utilsdb.completar_historia_usuario(hu.codigo_hu, ctx_ejecucion.id_ticket)

            except Exception as exc:
                logger.debug("Fallo en HU | codigo=%s | error=%s", hu.codigo_hu, exc)
                error_image = logger.error("Fallo en HU | codigo=%s | error=%s", hu.codigo_hu, exc)
                logger.debug("Ruta del pantallazo de error: %s", error_image)
                assert isinstance(error_image, Path), "Se esperaba que error_image fuera tipo Path"

                # Notificar a ambos usuarios (soporte y negocio)
                self._notificar_error(hu, exc, screenshot=error_image)
                self._notificar_error(hu, exc, screenshot=error_image, soporte=True)
                assert self._ctx_app.ctx_ejecucion is not None, "ctx_ejecucion no puede ser None"

                self._utilsdb.actualizar_ticket(
                    self._ctx_app.ctx_ejecucion.id_ticket, f"ERROR EN {hu.codigo_hu}"
                )
                codigo_salida = 1
                break

        fin = time.time()
        tiempo_total = time.strftime("%H:%M:%S", time.gmtime(fin - inicio))

        logger.info("Tiempo total de ejecución: %f segundos", fin - inicio)
        logger.info("Tiempo total de ejecución formateado: %s", tiempo_total)

        self._notificador.notificar(
            asunto=str(self._config.NOTIFICACION_FIN),
            detalles=(
                f"""Ël proceso RPA ha finalizado correctamente. Todas las tareas
                programadas se completaron. Por favor revise el historial de
                mensajes para los resultados. Tiempo total de ejecución: {tiempo_total}"""
            ),
            estado="completado",
        )

        logger.info("%s | codigo_salida=%d", self._config.root.logs.mensaje_final, codigo_salida)
        logger.info(self._config.root.logs.mensaje_final)

        if codigo_salida == 0 and self._ctx_app.ctx_ejecucion is not None:
            self._utilsdb.actualizar_ticket(
                id_ticket=self._ctx_app.ctx_ejecucion.id_ticket,
                observaciones="PROCESO RPA FINALIZADO CORRECTAMENTE",
                estado=1,
            )
        return codigo_salida

    def _notificar_error(
        self, hu: HistoriaUsuario, exc: Exception, screenshot: Path, soporte: bool = False
    ) -> None:
        adjuntos: list[Path] = [screenshot]  # Se envia el pantallazo para cualquier correo
        if soporte:
            # Obtener ruta de log para adjuntar al correo de soporte
            ruta_log = obtener_ruta_log()
            if ruta_log is not None and ruta_log.exists():
                adjuntos.append(ruta_log)

        adjuntos_finales = [str(adjunto) for adjunto in adjuntos if adjunto.exists()]
        self._notificador.notificar(
            asunto=str(self._config.NOTIFICACION_ERROR),
            detalles=(
                f"""El proceso RPA finalizó debido a un error durante la ejecución. Revise 
                el detalle del error en el registro correspondiente e intente nuevamente si 
                es necesario. Detalle del error: error en {hu.nombre} - {str(exc)}"""
            ),
            estado="error",
            adjuntos=adjuntos_finales if adjuntos_finales else None,
            soporte=soporte,
        )
