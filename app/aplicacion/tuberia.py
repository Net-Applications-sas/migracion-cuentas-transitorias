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
        """Ejecuta las historias de usuario activas en orden, notificando el
        inicio, los errores y el fin del proceso completo.

        Returns:
            int: código de salida del proceso (0 si todas las HUs se
            completaron, 1 si alguna falló).
        """
        inicio = time.time()  # Necesario para calcular el tiempo total de ejecución y registrarlo

        logger.info(self._config.root.logs.mensaje_inicio)
        logger.info("HU recibidas: %d", len(self._historias_usuario))

        self._notificador.notificar(
            asunto=(self._config.NOTIFICACION_INICIO),
            detalles=(self._config.MENSAJE_NOTIFICACION_INICIO),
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

                msg = "ejecución HU | codigo=%s | nombre=%s | proceso=%s"
                logger.info("Inicio " + msg, hu.codigo_hu, hu.nombre, self._config.NICKNAME_PROCESO)
                hu.ejecutar()
                logger.info("Fin " + msg, hu.codigo_hu, hu.nombre, self._config.NICKNAME_PROCESO)

                if hu.codigo_hu != "HU00" and ctx_ejecucion is not None:
                    self._utilsdb.completar_historia_usuario(hu.codigo_hu, ctx_ejecucion.id_ticket)

            except Exception as exc:
                logger.debug("Fallo en HU | codigo=%s | error=%s", hu.codigo_hu, exc)
                error_image = logger.error("Fallo en HU | codigo=%s | error=%s", hu.codigo_hu, exc)
                logger.debug("Ruta del pantallazo de error: %s", error_image)

                # Notificar a ambos usuarios (soporte y negocio)
                self._notificar_error(hu, exc, screenshot=error_image)
                self._notificar_error(hu, exc, screenshot=error_image, soporte=True)

                ctx = self._ctx_app.ctx_ejecucion
                assert ctx is not None, "ctx_ejecucion no puede ser None"

                self._utilsdb.actualizar_ticket(ctx.id_ticket, f"ERROR EN {hu.codigo_hu}")
                codigo_salida = 1
                break

        fin = time.time()
        tiempo_total = time.strftime("%H:%M:%S", time.gmtime(fin - inicio))

        logger.info("Tiempo total de ejecución: %f segundos", fin - inicio)
        logger.info("Tiempo total de ejecución formateado: %s", tiempo_total)

        if codigo_salida == 0 and self._ctx_app.ctx_ejecucion is not None:
            self._utilsdb.actualizar_ticket(
                id_ticket=self._ctx_app.ctx_ejecucion.id_ticket,
                observaciones="PROCESO RPA FINALIZADO CORRECTAMENTE",
                estado=1,
            )

        # El correo de fin debe reflejar el resultado real: un fallo en una HU
        # no puede reportarse con estado "completado" al negocio.
        estado_final = "completado" if codigo_salida == 0 else "error"
        self._notificador.notificar(
            asunto=str(self._config.NOTIFICACION_FIN),
            detalles=(self._config.MENSAJE_NOTIFICACION_FINAL.format(tiempo_total=tiempo_total)),
            estado=estado_final,
        )

        logger.info("%s | codigo_salida=%d", self._config.root.logs.mensaje_final, codigo_salida)
        logger.info(self._config.root.logs.mensaje_final)
        return codigo_salida

    def _notificar_error(
        self, hu: HistoriaUsuario, exc: Exception, screenshot: Path | None, soporte: bool = False
    ) -> None:
        adjuntos: list[Path] = []  # Se envia el pantallazo para cualquier correo
        if screenshot is not None and screenshot.exists():
            adjuntos.append(screenshot)

        if soporte:
            # Obtener ruta de log para adjuntar al correo de soporte
            ruta_log = obtener_ruta_log()
            if ruta_log is not None and ruta_log.exists():
                adjuntos.append(ruta_log)

        adjuntos_finales = [str(adjunto) for adjunto in adjuntos if adjunto.exists()]
        self._notificador.notificar(
            asunto=str(self._config.NOTIFICACION_ERROR),
            detalles=(self._config.MENSAJE_NOTIFICACION_ERROR.format(hu=hu.codigo_hu, error=exc)),
            estado="error",
            adjuntos=adjuntos_finales if adjuntos_finales else None,
            soporte=soporte,
        )
