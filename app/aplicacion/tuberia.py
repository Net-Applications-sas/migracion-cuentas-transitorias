import logging

from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario
from app.libreria.excepciones import ErrorRpa

logger = logging.getLogger(__name__)


class Tuberia:
    """Ejecuta una lista de historias de usuario en orden, notificando
    inicio, errores y fin del proceso completo.
    """

    def __init__(self, hus_ejecutar: list[HistoriaUsuario], ctx_app: ContextoApp) -> None:
        self._historias_usuario = hus_ejecutar
        self._config = ctx_app.configuracion
        self._notificador = ctx_app.notificador
        self._historias_activas = ctx_app.ctx_ejecucion.historias_activas
        self._base_datos = ctx_app.basedatos

    def _actualizar_estado_hu(self, cod_hu: str) -> None:
        cursor = self._base_datos.conectar()
        try:
            query = f"""
            UPDATE {self._config.root.base_datos.esquema}.control_hu 
            SET estado_actual = 1
            WHERE codigo_hu = ? 
            """
            cursor.ejecutar(consulta=query, parametros=(cod_hu,))
            cursor.confirmar()
        except Exception as exc:
            logger.exception("No se pudo actualiza el estado de la historia %s", cod_hu, str(exc))
            raise ErrorRpa from exc

    def ejecutar(self) -> int:
        # Mensaje necesario para tracking de resultados
        logger.info(self._config.root.logs.mensaje_inicio)
        # todo: activar notificación de inicio de ejecución
        # self._notificador.notificar(
        #     asunto=str(self._config.NOTIFICACION_INICIO),
        #     detalles=(
        #         "El proceso RPA ha iniciado correctamente. "
        #         "Durante la ejecución, se informará el estado del proceso, "
        #         "incluyendo su finalización o cualquier error que pueda presentarse."
        #     ),
        #     estado="pendiente",
        # )

        codigo_salida = 0

        for hu in self._historias_usuario:
            try:
                # Solo ejecuta las historias de usuario que estan activas
                # En el caso de la HU00; siempre se debe ejecutar
                if hu.codigo_hu in self._historias_activas or hu.codigo_hu == "HU00":
                    logger.info("Ejecutando historia de usuario: %s", hu.nombre)
                    hu.ejecutar()  # Se ejecuta el contenido principal de cada hu
                    # Si la historia de usuario se ejecuta bien, se debe actualizar en la db
                    self._actualizar_estado_hu(cod_hu=hu.codigo_hu)
            except Exception as exc:
                logger.error("Error en la historia de usuario '%s'", hu.nombre)
                logger.error("Mensaje de error %s", str(exc))
                self._notificador.notificar(
                    asunto=str(self._config.NOTIFICACION_ERROR),
                    detalles=(
                        "El proceso RPA finalizó debido a un error durante la ejecución. "  # noqa: E501
                        "Revise el detalle del error en el registro correspondiente e intente nuevamente si es necesario. "  # noqa: E501
                        f"Detalle del error: error en {hu.nombre} - {str(exc)}"
                    ),
                    estado="error",
                )
                codigo_salida = 1
                break

        # todo: activar notificación de finalización
        # self._notificador.notificar(
        #     asunto=str(self._config.NOTIFICACION_FIN),
        #     detalles=(
        #         "El proceso RPA ha finalizado correctamente. "
        #         "Todas las tareas programadas se completaron. "
        #         "Por favor revise el historial de mensajes para los resultados. "
        #     ),
        #     estado="completado",
        # )
        logger.info(self._config.root.logs.mensaje_final)

        return codigo_salida
