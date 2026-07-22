import logging
from pathlib import Path

from app.aplicacion.funciones.parametros_config import ConexionBasedatos
from app.aplicacion.notificaciones.servicio_notificacion import ServicioNotificacion
from app.dominio.configuracion import Configuracion
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.entidades.correo import ConfigRemitenteCorreo
from app.infraestructura.base_datos.servidor_sql import ServidorSQL
from app.infraestructura.correo.servicio_ews import RemitenteCorreoEWS
from app.libreria.configuracion_logging import configurar_logging

logger = logging.getLogger(__name__)


def arranque() -> ContextoApp:
    """Carga configuración, prepara logging y construye las
    dependencias compartidas por todas las historias de usuario.
    """
    config_raiz = Configuracion()  # type: ignore - configuración de entorno desde raíz

    raiz_logs = Path(config_raiz.logs.carpeta_raiz)
    configurar_logging(
        raiz_logs / "logs_auditoria", raiz_logs / "capturas_pantalla", nivel="DEBUG"
    )
    logger.debug("Configuración de entorno cargada")

    base_datos = ServidorSQL(config_bd=config_raiz.base_datos)

    config_ews = ConfigRemitenteCorreo(
        id_cliente=config_raiz.ews.id_cliente,
        id_tenant=config_raiz.ews.id_tenant,
        usuario=config_raiz.ews.usuario,
        secreto=config_raiz.ews.secreto,
        servidor=config_raiz.ews.servidor,
    )

    cargador_bd = ConexionBasedatos(configuracion=config_raiz, base_datos=base_datos)
    config = cargador_bd.obtener_base_datos_config()
    correos_to, correos_cc = cargador_bd.obtener_correos_notificacion()
    logger.info("Configuración cargada correctamente desde la base de datos")

    notificador = ServicioNotificacion(
        remitente=RemitenteCorreoEWS(configuracion=config_ews),
        config=config,
        para=correos_to,
        cc=correos_cc,
    )

    return ContextoApp(
        configuracion_raiz=config_raiz,
        base_datos=base_datos,
        notificador=notificador,
        config=config,
    )
