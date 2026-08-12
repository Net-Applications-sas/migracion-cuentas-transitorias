import logging

from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.base_datos import PuertoBaseDatos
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
        self._ctx_app = ctx_app
        self._base_datos = ctx_app.basedatos
        self._esquema = ctx_app.configuracion.root.base_datos.esquema

    @staticmethod
    def _actualizar_estado_hu(
        db: PuertoBaseDatos, esquema: str, cod_hu: str, id_ticket: int
    ) -> None:
        if cod_hu == "HU00":
            logger.info("Historia de usuario HU00 no se debe actualizar en base de datos")
            return

        query = f"UPDATE {esquema}.control_hu SET estado = 1 WHERE codigo_hu = ? AND id_ticket = ?"

        try:
            logger.info("Actualizando estado de la historia de usuario: %s", cod_hu)
            cursor = db.conectar()
            cursor.ejecutar(query, (cod_hu, id_ticket))
            cursor.confirmar()
            logger.info("Historia de usuario: %s actualizada correctamente", cod_hu)
        except Exception as exc:
            msg = "No se pudo actualizar el estado de la historia de usuario"
            logger.exception("%s %s", msg, cod_hu)
            raise ErrorRpa(msg, exc) from exc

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
                # Se consulta ctx_ejecucion en cada iteración, directamente desde ctx_app,
                # así siempre se ve la versión más reciente (después de que HU00 la asigne)
                # Solo ejecuta las historias de usuario que estan activas
                # En el caso de la HU00; siempre se debe ejecutar
                ctx_ejecucion = self._ctx_app.ctx_ejecucion
                hu_activas = ctx_ejecucion.historias_activas if ctx_ejecucion else []
                es_hu00 = hu.codigo_hu == "HU00"
                debe_ejecutar = es_hu00 or hu.codigo_hu in hu_activas

                if not debe_ejecutar:
                    logger.info("Historia de usuario %s no está activa, se omite", hu.nombre)
                    continue

                logger.info("Inicio ejecución historia de usuario: %s", hu.nombre)
                hu.ejecutar()  # Se ejecuta el contenido principal de cada hu
                logger.info("Fin ejecución historia de usuario: %s", hu.nombre)
                self._actualizar_estado_hu(
                    self._base_datos,
                    self._esquema,
                    hu.codigo_hu,
                    self._ctx_app.ctx_ejecucion.id_ticket if self._ctx_app.ctx_ejecucion else 0,
                )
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
