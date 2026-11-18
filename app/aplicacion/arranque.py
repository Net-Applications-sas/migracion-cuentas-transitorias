import logging
from pathlib import Path

from app.aplicacion.funciones import obtener_correos_insumo
from app.aplicacion.funciones.parametros_config import ConexionBasedatos
from app.aplicacion.notificaciones.servicio_notificacion import ServicioNotificacion
from app.dominio.configuracion import ConfiguracionRoot
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.entidades.correo import ConfigRemitenteCorreo
from app.infraestructura.base_datos.servidor_sql import ServidorSQL
from app.infraestructura.correo.servicio_ews import RemitenteCorreoEWS
from app.libreria.configuracion_logging import configurar_logging

logger = logging.getLogger(__name__)


class ArranqueBot:
    @classmethod
    def arranque(cls) -> ContextoApp:
        """Realiza el arranque del bot: carga la configuración raíz (.env) y la
        de la base de datos, configura el logging y el servicio de correo, y
        construye el contexto de la aplicación.

        Returns:
            ContextoApp: contexto de la aplicación con la configuración, la
            conexión a base de datos y el notificador listos para usar.
        """
        logger.info("Iniciando arranque del asistente digital")

        try:
            config_raiz = ConfiguracionRoot()  # type: ignore - configuración de entorno
            base_datos = ServidorSQL(config_bd=config_raiz.base_datos)
            cargador_bd = ConexionBasedatos(config_raiz, base_datos=base_datos)
            config = cargador_bd.obtener_base_datos_config(config_raiz=config_raiz)
            raiz_logs = Path(config_raiz.logs.carpeta_raiz)
            configurar_logging(raiz_logs / "logs_auditoria", raiz_logs / "capturas_pantalla")
            notificador = cls._configurar_correo(config_raiz, config)
            contexto = ContextoApp(config, base_datos, notificador)
        except Exception as exc:
            logger.exception("Fallo durante el arranque del asistente digital %s", exc)
            raise Exception("Fallo durante el arranque del asistente digital") from exc

        logger.info("Configuración cargada correctamente desde la base de datos")
        return contexto

    @staticmethod
    def _configurar_correo(config_raiz: ConfiguracionRoot, config) -> ServicioNotificacion:
        config_ews = ConfigRemitenteCorreo(
            id_cliente=config_raiz.ews.id_cliente,
            id_tenant=config_raiz.ews.id_tenant,
            usuario=config_raiz.ews.usuario,
            secreto=config_raiz.ews.secreto,
            servidor=config_raiz.ews.servidor,
        )
        destinatarios = obtener_correos_insumo.obtener_correos_notificacion(config)
        return ServicioNotificacion(RemitenteCorreoEWS(config_ews), config, destinatarios)
