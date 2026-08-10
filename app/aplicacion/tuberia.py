import logging

from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario
from app.libreria.excepciones import ErrorRpa

logger = logging.getLogger(__name__)


class Tuberia:
    """Ejecuta una lista de historias de usuario en orden, notificando inicio, errores y
    fin del proceso completo."""

    def __init__(self, hus_ejecutar: list[HistoriaUsuario], ctx_app: ContextoApp) -> None:
        self._historias_usuario = hus_ejecutar
        self._config = ctx_app.configuracion
        self._notificador = ctx_app.notificador
        self._contexto = ctx_app.ctx_ejecucion
        self._base_datos = ctx_app.basedatos

    def _actualizar_estado_hu(self, cod_hu: str) -> None:
        query = "UPDATE ?.control_hu SET estado_actual = 1 WHERE codigo_hu = ?"

        try:
            cursor = self._base_datos.conectar()
            cursor.ejecutar(query, (self._config.root.base_datos.esquema, cod_hu))
            cursor.confirmar()
        except Exception as exc:
            logger.exception("No se pudo actualiza el estado de la historia %s", cod_hu, str(exc))
            raise ErrorRpa from exc

    def ejecutar(self) -> int:
        # Mensaje necesario para tracking de resultados
        logger.info(self._config.root.logs.mensaje_inicio)
        # self._notificador.notificar(
        #     asunto=str(self._config.NOTIFICACION_INICIO),
        #     detalles=(
        #         """El proceso RPA ha iniciado correctamente. Durante la ejecución,
        #         se informará el estado del proceso, incluyendo su finalización o
        #         cualquier error que pueda presentarse."""
        #     ),
        #     estado="pendiente",
        # )

        codigo_salida = 0

        for hu in self._historias_usuario:
            try:
                # Solo ejecuta las historias de usuario que estan activas
                # En el caso de la HU00; siempre se debe ejecutar
                hu_activas = self._contexto.historias_activas if self._contexto else []
                es_hu00 = hu.codigo_hu == "HU00"
                debe_ejecutar = es_hu00 or hu.codigo_hu in hu_activas

                if not debe_ejecutar:
                    logger.info("Historia de usuario %s no está activa, se omite", hu.nombre)
                    continue

                logger.info("Ejecutando historia de usuario: %s", hu.nombre)
                hu.ejecutar()  # Se ejecuta el contenido principal de cada hu
                logger.info("Historia de usuario completada: %s", hu.nombre)
                self._actualizar_estado_hu(cod_hu=hu.codigo_hu)
            except Exception as exc:
                logger.error("Error en la historia de usuario '%s'", hu.nombre)
                logger.error("Mensaje de error %s", str(exc))
                self._notificador.notificar(
                    asunto=str(self._config.NOTIFICACION_ERROR),
                    detalles=(
                        f"""El proceso RPA finalizó debido a un error durante la ejecución. Revise 
                        el detalle del error en el registro correspondiente e intente nuevamente si 
                        es necesario. Detalle del error: error en {hu.nombre} - {str(exc)}"""
                    ),
                    estado="error",
                )
                codigo_salida = 1
                break

        # self._notificador.notificar(
        #     asunto=str(self._config.NOTIFICACION_FIN),
        #     detalles=(
        #         """Ël proceso RPA ha finalizado correctamente. Todas las tareas
        #         programadas se completaron. Por favor revise el historial de
        #         mensajes para los resultados."""
        #     ),
        #     estado="completado",
        # )
        logger.info(self._config.root.logs.mensaje_final)
        return codigo_salida
