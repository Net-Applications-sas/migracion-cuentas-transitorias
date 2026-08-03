import logging
from pathlib import Path

from app.aplicacion.funciones.parametros_config import ConexionBasedatos
from app.aplicacion.notificaciones.servicio_notificacion import ServicioNotificacion
from app.dominio.configuracion import ConfiguracionApp, ConfiguracionRoot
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

            id_ticket: int = cls._obtener_ticket_insumo(base_datos, config_raiz.base_datos.esquema)

            cargador_bd = ConexionBasedatos(config_raiz, base_datos=base_datos)
            config = cargador_bd.obtener_base_datos_config(config_raiz=config_raiz)

            raiz_logs = Path(config_raiz.logs.carpeta_raiz)
            configurar_logging(raiz_logs / "logs_auditoria", raiz_logs / "capturas_pantalla")

            notificador = cls._configurar_correo(config_raiz, cargador_bd, config)
            hu_activas = cls._obtener_historias_activas(
                base_datos, config_raiz.base_datos.esquema, config, id_ticket
            )

            # Contexto dinamico dependiendo de la ejecución/re-ejecución actual
            contexto = ContextoApp(
                config, base_datos, notificador, ContextoEjecucion(hu_activas, id_ticket)
            )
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
    def _buscar_ticket_activo(db: PuertoBaseDatos, esquema: str) -> int | None:
        try:
            logger.info("Buscando ticket de insumo activo")
            query = f"""SELECT id_ticket FROM {esquema}.ticket_insumo WHERE estado = ? 
            ORDER BY fecha_creacion DESC"""
            resultado = db.seleccionar(consulta=query, parametros=(0,))
            if resultado:
                assert isinstance(resultado[0][0], int)
                return resultado[0][0]
            return None
        except Exception as exc:
            logger.exception("Error realizando la consulta de ticket de insumo %s", exc)
            raise ErrorRpa("Error realizando la consulta de ticket de insumo %s", str(exc)) from exc

    @staticmethod
    def _crear_nuevo_ticket(db: PuertoBaseDatos, esquema: str) -> int:
        import socket

        # todo: dinamizar el tipo de reporte al crear un nuevo ticket de insumo
        try:
            logger.info("Creando un nuevo ticket de insumo")
            nombre_maquina: str = socket.gethostname()
            query = f"""INSERT INTO {esquema}.ticket_insumo (maquina, tipo_reporte) 
            OUTPUT INSERTED.id_ticket VALUES (?, ?)"""
            cursor = db.conectar()
            cursor.ejecutar(query, (nombre_maquina, "reporte-interno"))
            id_ticket = cursor.obtener_una()
            cursor.confirmar()

            if not id_ticket:
                raise ValueError("Error al crear un nuevo ticket de insumo, no se obtuvo el ID")
            assert isinstance(id_ticket, int)
            return id_ticket
        except Exception as exc:
            logger.exception("Error creando un nuevo ticket de insumo %s", exc)
            raise ErrorRpa("Error realizando la creación de ticket de insumo %s", str(exc)) from exc

    @staticmethod
    def _obtener_ticket_insumo(db: PuertoBaseDatos, esquema: str) -> int:
        try:
            ticket = ArranqueBot._buscar_ticket_activo(db, esquema)
            if ticket is not None:
                return ticket

            logger.info("No se encontró un ticket de insumo activo, se procede a crear uno nuevo")
            return ArranqueBot._crear_nuevo_ticket(db, esquema)

        except Exception as exc:
            logger.exception("Error realizando la consulta de ticket de insumo %s", exc)
            raise ErrorRpa("Error realizando la consulta de ticket de insumo %s", str(exc)) from exc

    @staticmethod
    def _obtener_historias_por_ticket(
        db: PuertoBaseDatos, esquema: str, id_ticket: int
    ) -> list[str] | None:
        logger.info("Consultando historias de usuario asociadas al ticket %s", id_ticket)
        query = f"SELECT codigo_hu FROM {esquema}.control_hu WHERE id_ticket = ? AND estado = ?"

        try:
            resultado = db.seleccionar(consulta=query, parametros=(id_ticket, 0))
            historias = [str(row[0]) for row in (resultado or [])]
            return historias if historias else None
        except Exception as exc:
            msg = "Error realizando consulta historias usuario %s %s", id_ticket, exc
            logger.exception(msg)
            raise ErrorRpa(msg) from exc

    @staticmethod
    def _configurar_historias_por_ticket(
        db: PuertoBaseDatos, esquema: str, id_ticket: int, historias: list[str]
    ) -> None:
        logger.info("Configurando historias de usuario para el ticket %s", id_ticket)
        query = f"INSERT INTO {esquema}.control_hu (codigo_hu, id_ticket) VALUES (?, ?)"
        parametros = [(historia, id_ticket) for historia in historias]

        try:
            cursor = db.conectar()
            cursor.ejecutar_muchos(consulta=query, parametros=parametros)
            cursor.confirmar()
        except Exception as exc:
            msg = "Error configurando historias usuario %s %s", id_ticket, exc
            logger.exception(msg)
            raise ErrorRpa(msg) from exc

    @staticmethod
    def _obtener_historias_activas(
        db: PuertoBaseDatos, esquema: str, config: ConfiguracionApp, id_ticket: int
    ) -> list[str]:
        # Consulta el estado actual de las historias de usuario activas
        logger.info("Realizando consulta de historias de usuario activas")
        try:
            historias_por_ticket = ArranqueBot._obtener_historias_por_ticket(db, esquema, id_ticket)
            if not historias_por_ticket:
                # todo: crear historias de usuario por defecto para el ticket actual
                historias = config.HISTORIAS_ACTIVAS
                ArranqueBot._configurar_historias_por_ticket(db, esquema, id_ticket, historias)
                return historias

            assert historias_por_ticket is not None
            return historias_por_ticket

        except Exception as exc:
            logger.exception("Error realizando la consulta de historias de usuario activas %s", exc)
            raise ErrorRpa("Error realizando la obtención de historias de usuario activas") from exc
