import logging
from pathlib import Path

from app.aplicacion.contexto import ContextoApp
from app.aplicacion.funciones.parametros_config import ConexionBasedatos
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
    configuracion_raiz = Configuracion()  # type: ignore - configuración de entorno desde raíz

    raiz_logs = Path(configuracion_raiz.logs.carpeta_raiz)
    configurar_logging(
        raiz_logs / "logs_auditoria", raiz_logs / "capturas_pantalla", nivel="DEBUG"
    )
    logger.debug("Configuración de entorno cargada")

    base_datos = ServidorSQL(config_bd=configuracion_raiz.base_datos)

    config_ews = ConfigRemitenteCorreo(
        id_cliente=configuracion_raiz.ews.id_cliente,
        id_tenant=configuracion_raiz.ews.id_tenant,
        usuario=configuracion_raiz.ews.usuario,
        secreto=configuracion_raiz.ews.secreto,
        servidor=configuracion_raiz.ews.servidor,
    )

    cargador_bd = ConexionBasedatos(
        configuracion=configuracion_raiz, base_datos=base_datos
    )
    config = cargador_bd.obtener_base_datos_config()
    logger.info("Configuración cargada correctamente desde la base de datos")

    notificador = ServicioNotificacion(
        remitente=RemitenteCorreoEWS(configuracion=config_ews),
        config=config,
        para=cargador_bd.obtener_correos_notificacion(),
    )

    return ContextoApp(
        configuracion_raiz=configuracion_raiz,
        base_datos=base_datos,
        notificador=notificador,
        config=config,
    )
