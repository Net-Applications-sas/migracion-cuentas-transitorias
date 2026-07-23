import logging
from pathlib import Path

from app.aplicacion.funciones.parametros_config import ConexionBasedatos
from app.aplicacion.notificaciones.servicio_notificacion import ServicioNotificacion
from app.dominio.configuracion import ConfiguracionRoot
from app.dominio.entidades.contexto import ContextoApp, ContextoEjecucion
from app.dominio.entidades.correo import ConfigRemitenteCorreo
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.infraestructura.base_datos.servidor_sql import ServidorSQL
from app.infraestructura.correo.servicio_ews import RemitenteCorreoEWS
from app.libreria.configuracion_logging import configurar_logging
from app.libreria.excepciones import ErrorRpa

logger = logging.getLogger(__name__)


class ArranqueBot:
    @classmethod
    def arranque(cls) -> ContextoApp:
        logger.info("Iniciando arranque del asistente digital")

        try:
            config_raiz = ConfiguracionRoot()  # type: ignore - configuración de entorno
            base_datos = ServidorSQL(config_bd=config_raiz.base_datos)
            cargador_bd = ConexionBasedatos(config_raiz, base_datos=base_datos)
            config = cargador_bd.obtener_base_datos_config(config_raiz=config_raiz)

            raiz_logs = Path(config_raiz.logs.carpeta_raiz)
            configurar_logging(raiz_logs / "logs_auditoria", raiz_logs / "capturas_pantalla")

            notificador = cls._configurar_correo(config_raiz, cargador_bd, config)
            ctx_ejecucion = cls._configurar_ejecución(base_datos, config_raiz.base_datos.esquema)

            # Contexto dinamico dependiendo de la ejecución/re-ejecución actual
            contexto = ContextoApp(config, base_datos, notificador, ctx_ejecucion)
        except Exception:
            logger.exception("Fallo durante el arranque del asistente digital")
            raise

        logger.info("Configuración cargada correctamente desde la base de datos")
        return contexto

    @staticmethod
    def _configurar_correo(
        config_raiz: ConfiguracionRoot, cargador_bd: ConexionBasedatos, config
    ) -> ServicioNotificacion:
        config_ews = ConfigRemitenteCorreo(
            id_cliente=config_raiz.ews.id_cliente,
            id_tenant=config_raiz.ews.id_tenant,
            usuario=config_raiz.ews.usuario,
            secreto=config_raiz.ews.secreto,
            servidor=config_raiz.ews.servidor,
        )
        correos_to, correos_cc = cargador_bd.obtener_correos_notificacion()

        return ServicioNotificacion(RemitenteCorreoEWS(config_ews), config, correos_to, correos_cc)

    @staticmethod
    def _configurar_ejecución(db: PuertoBaseDatos, esquema: str) -> ContextoEjecucion:
        # Consulta el estado actual de las historias de usuario activas
        try:
            logger.info("Realizando consulta de historias de usuario activas")
            query = f"""
            SELECT ch.codigo_hu 
            FROM {esquema}.control_hu ch
            WHERE ch.estado_actual = ? AND ch.estado_ejecucion = ?
            """
            # Estado actual 0 = No iniciado, error/novedad ejecución
            # Estado actual 1 = Ejecución completa
            # Estado ejecucion 1 = Historia de usuario activa
            # Estado ejecución 0 = Historia de usuario desactivada
            resultado = db.seleccionar(consulta=query, parametros=(0, 1))
            historias_activas = [str(row[0]) for row in (resultado or [])]
            return ContextoEjecucion(historias_activas)
        except Exception as exc:
            logger.exception("Error realizando la consulta %s", exc)
            raise ErrorRpa("Error realizando la obtención de historias de usuario activas") from exc
