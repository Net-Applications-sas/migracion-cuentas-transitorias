import logging
import re
from datetime import date, datetime, timedelta
from enum import StrEnum
from pathlib import Path

import pandas as pd

from app.aplicacion.funciones.parametros_config import ConfiguracionApp
from app.dominio.entidades.contexto import ContextoApp, ContextoEjecucion
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario
from app.libreria.excepciones import (
    ErrorHojasFaltanteEnArchivoInsumo,
    ErrorInsumoNoEncontrado,
    ErrorRpa,
)
from app.libreria.utils import obtener_nombre_mes


class TipoReporte(StrEnum):
    INTERNO = "reporte-interno"
    CIERRE = "reporte-cierre"


logger = logging.getLogger(__name__)


class DespliegueAmbienteUS00(HistoriaUsuario):
    codigo_hu = "HU00"

    def __init__(self, config: ConfiguracionApp, db: PuertoBaseDatos, ctx: ContextoApp) -> None:
        self._config = config
        self._db = db
        self._contexto_app = ctx
        self._esquema = config.root.base_datos.esquema

    def ejecutar(self) -> None:
        # Carpetas locales de ejecución
        root = self._config.FOLDER_LOCAL
        temp = f"{root}\\{self._config.RUTA_TEMPORALES}"
        carpetas_a_crear: tuple = (temp, self._config.RUTA_INPUT, self._config.RUTA_OUTPUT)
        # Crea la carpetas necesarias para la ejecución
        self._crear_carpetas(carpetas_a_crear)

        if self._config.DEPURAR_LOGS:  # Se activa unicamente con la bandera
            carpeta_logs = Path(self._config.root.logs.carpeta_raiz)
            dias_permanencia = self._config.TIEMPO_DIAS_DEPURAR_LOG
            carpeta_temporal = Path(self._config.FOLDER_LOCAL) / self._config.RUTA_TEMPORALES

            self._depurar_logs(carpeta_logs, dias_permanencia)
            self._depurar_elementos_temporales(carpeta_temporal, dias_permanencia)

        # Validar el archivo de insumo inicial
        archivo_insumo = f"{self._config.RUTA_INPUT}\\{self._config.NOMBRE_INSUMO}.xlsx"
        self._archivo_configuracion(ruta_archivo=archivo_insumo, hojas=self._config.HOJAS_INSUMO)

        # Creación y validación de los tickets de insumo y la información de las hitorias de usuario
        id_ticket = self._obtener_ticket_insumo()
        hu_activas = self._obtener_historias_activas(
            self._db, self._config.root.base_datos.esquema, self._config, id_ticket
        )
        self._contexto_app.ctx_ejecucion = ContextoEjecucion(hu_activas, id_ticket)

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
        cursor = db.conectar()

        try:
            cursor.ejecutar_muchos(consulta=query, parametros=parametros)
            cursor.confirmar()
        except Exception as exc:
            msg = "Error configurando historias usuario %s %s", id_ticket, exc
            logger.exception(msg)
            raise ErrorRpa(msg) from exc
        finally:
            cursor.cerrar()

    @staticmethod
    def _obtener_historias_activas(
        db: PuertoBaseDatos, esquema: str, config: ConfiguracionApp, id_ticket: int
    ) -> list[str]:
        # Consulta el estado actual de las historias de usuario activas
        logger.info("Realizando consulta de historias de usuario activas")
        try:
            historias_por_ticket = DespliegueAmbienteUS00._obtener_historias_por_ticket(
                db, esquema, id_ticket
            )
            if not historias_por_ticket:
                historias = config.HISTORIAS_ACTIVAS
                DespliegueAmbienteUS00._configurar_historias_por_ticket(
                    db, esquema, id_ticket, historias
                )
                return historias

            if historias_por_ticket is None:
                raise ValueError("Las historias por ticket son None, debería tener valor consulta")

            return historias_por_ticket
        except Exception as exc:
            logger.exception("Error realizando la consulta de historias de usuario activas %s", exc)
            raise ErrorRpa("Error realizando la obtención de historias de usuario activas") from exc

    def _buscar_ticket_activo(self) -> int | None:
        query = f"""
        SELECT id_ticket FROM {self._esquema}.ticket_insumo WHERE estado = ? 
        AND DATEDIFF(HOUR, fecha_creacion, GETDATE()) < 20 ORDER BY fecha_creacion DESC
        """

        try:
            logger.info("Buscando ticket de insumo activo")
            resultado = self._db.seleccionar(consulta=query, parametros=(0,))
            if resultado and isinstance(resultado[0][0], int):
                return resultado[0][0]
            return None
        except Exception as exc:
            logger.exception("Error realizando la consulta de ticket de insumo %s", exc)
            raise ErrorRpa("Error realizando la consulta de ticket de insumo %s", str(exc)) from exc

    def _obtener_fecha_procesamiento_bot(self) -> date:
        # 1. Obtiene el mes -1 a la fecha actual
        # 2. Hacer consulta en la tabla de calendario cierre usando el mes obtenido
        nombre_mes = obtener_nombre_mes(mes_anterior=1)
        q = f"SELECT fecha_procesamiento_bot FROM {self._esquema}.calendario_cierre WHERE meses = ?"

        try:
            fecha_procesar = self._db.seleccionar(consulta=q, parametros=(nombre_mes,))
            logger.debug("Fecha de procesamiento encontrada para el mes: %s", nombre_mes)
            if not fecha_procesar:
                raise ErrorRpa("No se encontró fecha de procesamiento para el mes: %s", nombre_mes)

            fecha_procesar = fecha_procesar[0][0]
            if not isinstance(fecha_procesar, date):
                raise TypeError(f"Se esperaba un tipo date. Se recibió un {type(fecha_procesar)}")

            return fecha_procesar
        except Exception as exc:
            logger.exception("Error validando si es reporte de cierre %s", exc)
            raise ValueError("Error validando si es reporte de cierre") from exc

    def _obtener_bandera_cierre(self, fecha_procesar: date) -> bool:
        query = """
        WITH Fecha AS (SELECT CAST(? AS DATE) AS fecha) SELECT 1 FROM Fecha WHERE 
        (GETDATE() BETWEEN EOMONTH(GETDATE(), -1) AND fecha AND MONTH(GETDATE()) = MONTH(fecha) AND 
        YEAR(GETDATE()) = YEAR(fecha)) OR CAST(GETDATE() AS DATE) = fecha
        """

        try:
            bandera = self._db.seleccionar(consulta=query, parametros=(fecha_procesar,))
            return bool(bandera[0][0] if bandera else False)
        except Exception as exc:
            logger.exception("Error validando la bandera para saber si es reporte cierre: %s", exc)
            raise ErrorRpa("Error validando la bandera para saber si es reporte cierre") from exc

    def _obtener_tipo_reporte(self) -> TipoReporte:
        fecha_procesamiento: date = self._obtener_fecha_procesamiento_bot()
        es_fecha_cierre: bool = self._obtener_bandera_cierre(fecha_procesar=fecha_procesamiento)
        return TipoReporte.CIERRE if es_fecha_cierre else TipoReporte.INTERNO

    def _crear_nuevo_ticket(self) -> int:
        import socket

        nombre_maquina: str = socket.gethostname()
        fecha_actual: datetime = datetime.now()
        query = f"""
        INSERT INTO {self._esquema}.ticket_insumo (maquina, tipo_reporte, fecha_reporte)
        OUTPUT INSERTED.id_ticket VALUES (?, ?, ?)
        """
        cursor = self._db.conectar()

        try:
            logger.info("Creando un nuevo ticket de insumo")
            cursor.ejecutar(query, (nombre_maquina, self._obtener_tipo_reporte(), fecha_actual))
            id_ticket = cursor.obtener_una()
            cursor.confirmar()

            if not id_ticket or not isinstance(id_ticket, int):
                raise ValueError("Error creando nuevo ticket insumo, Id no obtenido correctamente")

            return id_ticket
        except Exception as exc:
            logger.exception("Error creando un nuevo ticket de insumo %s", exc)
            raise ErrorRpa("Error realizando la creación de ticket de insumo %s", str(exc)) from exc
        finally:
            cursor.cerrar()

    def _obtener_ticket_insumo(self) -> int:
        try:
            ticket = self._buscar_ticket_activo()  # Ticket de menos de 20 horas activo
            if ticket is not None:
                return ticket

            logger.info("No se encontró un ticket de insumo activo, se procede a crear uno nuevo")
            return self._crear_nuevo_ticket()  # Crear uno nuevo correspondiente a la máquina
        except Exception as exc:
            logger.exception("Error realizando la consulta de ticket de insumo %s", exc)
            raise ErrorRpa("Error realizando la consulta de ticket de insumo %s", str(exc)) from exc

    @staticmethod
    def _crear_carpetas(carpetas_a_crear: tuple) -> None:
        # Crea todas las carpetas necesarias que se le indiquen en los parámetros
        for carpeta in carpetas_a_crear:
            if not (path := Path(carpeta)).exists():
                path.mkdir(parents=True, exist_ok=True)
                logger.info("Carpeta creada correctamente: %s", path)
            else:
                logger.debug("La carpeta ya existe: %s", path)

    @staticmethod
    def _depurar_logs(carpeta_logs: Path, dias_permanencia: int) -> None:
        # Depurar todos los logs dependiendo de la fecha limite de permanencia
        limite = datetime.now() - timedelta(days=dias_permanencia)
        patron = re.compile(r"(\d{8})")

        for archivo in carpeta_logs.rglob("*"):
            if not archivo.is_file():
                continue

            match = patron.search(string=archivo.stem)
            if not match:
                logger.info("El archivo %s no cumple con el patrón esperado", archivo.name)
                continue

            try:
                fecha_archivo = datetime.strptime(match.group(1), "%Y%m%d")
                if fecha_archivo < limite:
                    archivo.unlink()  # Eliminar el archivo
                    logger.info("Archivo %s eliminado correctamente", archivo.name)

            except ValueError:
                logger.warning("Error eliminando archivo %s", archivo.name)

    @staticmethod
    def _archivo_configuracion(ruta_archivo: str, hojas: list[str]):
        # Validar si el archivo de insumos iniciales se encuentra presente
        # Si no se encuentra presenta, se debería notificar al usuario
        # Notificación dirigida al usuario mediante error controlado
        archivo = Path(ruta_archivo)
        if not archivo.exists():
            logger.warning("Archivo insumo no encontrado correctamente en la carpeta")
            raise ErrorInsumoNoEncontrado(insumo=archivo.name)

        # Después de validar si el insumo fue encontrado, se tiene que validar las hojas
        hojas_faltantes = DespliegueAmbienteUS00._validar_hojas_faltantes_insumo(
            archivo=pd.ExcelFile(ruta_archivo, engine="openpyxl"), hojas=hojas
        )

        logger.debug("Cantidad de hojas faltantes: %s", len(hojas_faltantes))
        if hojas_faltantes:
            raise ErrorHojasFaltanteEnArchivoInsumo(archivo.name, hojas_faltantes)

    @staticmethod
    def _depurar_elementos_temporales(carpeta_temporal: Path, dias_permanencia: int):
        # Iterar sobre la carpeta temporal para obtener los elementos y sub-elementos
        for elemento in carpeta_temporal.rglob("*"):
            logger.info("Validando elemento temporal: %s", elemento.name)
            fecha_creacion_str = re.search(r"(\d{8})", elemento.name)
            if fecha_creacion_str is None:
                logger.debug("No se encontró el patrón de fecha para comparar permanencia")
                continue

            try:
                fecha_creacion_dte = datetime.strptime(fecha_creacion_str.group(), "%d%m%Y")
            except Exception:
                logger.warning("La fecha [%s] no coincide con formato ddmmyyyy", fecha_creacion_str)
                continue

            dias_diferencia = (datetime.now() - fecha_creacion_dte).days
            if dias_diferencia >= dias_permanencia:
                if elemento.is_file() or elemento.is_symlink():
                    elemento.unlink()
                    logger.debug("Elemento temporal [%s] eliminado correctamente", elemento.name)

    @staticmethod
    def _validar_hojas_faltantes_insumo(archivo: pd.ExcelFile, hojas: list[str]) -> list[str]:
        # Validar las hojas faltantes en el archivo insumo
        # Si las hojas están incompletas se debe notificar por email
        # Notificación incluye el nombre de hojas faltantes y nombre insumo
        return [s for s in hojas if s not in archivo.sheet_names]
