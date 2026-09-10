"""Ejecuta una lista de historias de usuario en orden, notificando inicio, errores y
fin del proceso completo."""

import logging

from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario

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
                hu.ejecutar()  # Se ejecuta el contenido principal de cada hu con las actividades
                logger.info("Fin ejecución historia de usuario: %s", hu.nombre)

                if hu.codigo_hu != "HU00" and ctx_ejecucion is not None:
                    self._utilsdb.completar_historia_usuario(hu.codigo_hu, ctx_ejecucion.id_ticket)
            except Exception as exc:
                logger.warning("Error en la historia de usuario '%s'", hu.nombre)
                # Se captura el error para notifcarlo por medio de mensaje
                # todo: enviar por correo captura de pantalla en caso de eventual error
                captura_error = logger.error("Mensaje de error %s", str(exc))
                print("Error captura de error algmacenada en la siguiente ruta:", captura_error)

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
