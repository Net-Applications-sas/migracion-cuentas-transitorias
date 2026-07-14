import logging
from pathlib import Path

from app.aplicacion.contexto import ContextoApp
from app.aplicacion.funciones.parametros_config import CargadorConfigBaseDatos
from app.aplicacion.notificaciones.servicio_notificacion import ServicioNotificacion
from app.dominio.configuracion import Configuracion
from app.dominio.entidades.correo import ConfigRemitenteCorreo
from app.infraestructura.base_datos.servidor_sql import ServidorSQL
from app.infraestructura.correo.servicio_ews import RemitenteCorreoEWS
from app.libreria.configuracion_logging import configurar_logging

logger = logging.getLogger(__name__)


def arranque() -> ContextoApp:
    """Carga configuración, prepara logging y construye las
    dependencias compartidas por todas las historias de usuario.
    """
    configuracion = Configuracion()  # type: ignore - configuración de entorno desde raíz

    raiz_logs = Path(configuracion.logs.carpeta_raiz)
    configurar_logging(
        raiz_logs / "logs_auditoria", raiz_logs / "capturas_pantalla", nivel="DEBUG"
    )
    logger.debug("Configuración de entorno cargada")

    base_datos = ServidorSQL(config_bd=configuracion.base_datos)

    config_ews = ConfigRemitenteCorreo(
        id_cliente=configuracion.ews.id_cliente,
        id_tenant=configuracion.ews.id_tenant,
        usuario=configuracion.ews.usuario,
        secreto=configuracion.ews.secreto,
        servidor=configuracion.ews.servidor,
    )

    cargador_bd = CargadorConfigBaseDatos(
        configuracion=configuracion, base_datos=base_datos
    )
    config = cargador_bd.obtener_config_bd()
    logger.info("Configuración cargada correctamente desde la base de datos")
    logger.debug("Cantidad de parámetros obtenidos: %s", len(list(config.keys())))

    notificador = ServicioNotificacion(
        remitente=RemitenteCorreoEWS(configuracion=config_ews),
        config=config,
        para=cargador_bd.obtener_correos_notificacion(),
    )

    return ContextoApp(
        configuracion=configuracion,
        base_datos=base_datos,
        notificador=notificador,
        config=config,
    )
