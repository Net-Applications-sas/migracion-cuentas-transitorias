import logging
import re
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from typing_extensions import override

from app.aplicacion.funciones.parametros_config import ConfiguracionApp
from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.contexto import (
    ContextoApp,
    ContextoEjecucion,
    FilaCalendario,
    ParametrosReporte,
    TipoReporte,
)
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.dominio.puertos.interfaces.us import HistoriaUsuario
from app.dominio.services.fechas_reporte import (
    mes_actual,
    mes_anterior,
    planificar_dia,
)
from app.libreria.excepciones import (
    CalendarioIncompletoError,
    ErrorHojasFaltanteEnArchivoInsumo,
    ErrorInsumoNoEncontrado,
    ErrorRpa,
)

logger = logging.getLogger(__name__)


class DespliegueAmbienteUS00(HistoriaUsuario):
    codigo_hu = "HU00"
    formato = "%Y-%d-%m %H:%M:%S"

    def __init__(self, config: ConfiguracionApp, db: PuertoBaseDatos, ctx: ContextoApp) -> None:
        self._config, self._db = config, db
        self._contexto_app, self._esquema = ctx, config.root.base_datos.esquema
        self._utilsdb = UtilidadesDB(config=self._config, db=self._db)

    @override
    def ejecutar(self) -> None:
        """Despliega el ambiente de ejecución: crea carpetas locales, depura
        logs y temporales antiguos, valida el insumo Excel, obtiene o crea el
        ticket de ejecución, determina las HUs activas y planifica los
        parámetros del reporte del día, asignando el contexto de ejecución.

        Returns:
            None: no retorna ningún valor.
        """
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
            self._depurar_elementos_temporales(carpeta_temporal, dias_permanencia - 1)

        # todo: incluir validación de existencia de archivo de configuraciones
        # todo: si no existe tomarlo de un repositorio que contenga la versión más reciente insumo
        # Validar el archivo de insumo inicial
        archivo_insumo = f"{self._config.RUTA_INPUT}\\{self._config.NOMBRE_INSUMO}.xlsx"
        self._archivo_configuracion(ruta_archivo=archivo_insumo, hojas=self._config.HOJAS_INSUMO)

        # Creación y validación de los tickets de insumo y la información de las hitorias de usuario
        id_ticket = self._obtener_ticket_insumo()
        hu_activas = self._historias_activas(self._db, self._esquema, self._config, id_ticket)

        hoy = datetime.now()  # Se obtiene la fecha actual para planificar el reporte del día
        parametros_reporte = self.reporte(archivo_insumo, id_ticket, hoy)

        # La fecha del calendario (PA_STIDA) debe vivir en el ticket, no la fecha de creación
        self._utilsdb.actualizar_fecha_reporte(id_ticket, parametros_reporte.fecha)

        ejecutar_compensaciones = hoy not in self.rango_no_compensaciones(
            archivo=archivo_insumo,
            hoja=self._config.NOMBRE_HOJA_CALENDARIO,
            hoy=hoy,
        )

        self._contexto_app.ctx_ejecucion = ContextoEjecucion(
            historias_activas=hu_activas,
            id_ticket=id_ticket,
            parametros_reporte=parametros_reporte,
            ejecutar_compensaciones=ejecutar_compensaciones,
        )

    @staticmethod
    def rango_no_compensaciones(archivo: str, hoja: str, hoy: datetime) -> tuple[datetime, ...]:
        """Obtiene el rango de fechas para las cuales no se deben ejecutar el proceso de
        compensaciones, según el calendario de cierre y apertura en la hoja de calendario del
        archivo insumo."""
        df = pd.read_excel(
            archivo,
            sheet_name=hoja,
            engine="calamine",
            skiprows=1,
            usecols="B,E",  # Solo se usa las columnas de MES y ESPERAR DIAS HABILES
            dtype={"MESES": str},
        )
        # Agregar validación de números
        df["ESPERAR DIAS HABILES"] = (
            pd.to_numeric(df["ESPERAR DIAS HABILES"], errors="coerce").fillna(0).astype(int)
        )

        fila = df[df["MESES"] == mes_actual(hoy)].iloc[0]
        cantidad_dias = fila["ESPERAR DIAS HABILES"]  # Número de días hábiles para esperar
        primer_dia = hoy.replace(day=1)  # Primer día del mes actual

        while primer_dia.weekday() >= 5:
            primer_dia += timedelta(days=1)  # Avanzar al siguiente día hábil

        return tuple(d for d in (primer_dia + timedelta(days=i) for i in range(cantidad_dias)))

    def reporte(self, insumo: str, id_ticket: int, hoy: datetime) -> ParametrosReporte:
        """Planifica los parámetros del reporte del día leyendo la hoja de
        calendario del insumo (reutilizando los parámetros ya calculados si
        existen en el contexto de ejecución).

        Args:
            insumo (str): ruta del archivo de insumos Excel.
            id_ticket (int): identificador del ticket de ejecución actual.

        Returns:
            ParametrosReporte: parámetros del reporte del día (tipo CIERRE o
            BASE, fecha a procesar y ventana extemporánea).
        """
        ctx = self._contexto_app.ctx_ejecucion
        if ctx is not None and ctx.parametros_reporte is not None:
            return ctx.parametros_reporte

        mes = mes_anterior(hoy)
        df = pd.read_excel(
            insumo,
            sheet_name=self._config.NOMBRE_HOJA_CALENDARIO,
            engine="calamine",
            skiprows=1,
            usecols=self._config.COLS_REPORTES,
        )
        fila = df[df["MESES"] == mes].iloc[0]
        fila_reporte = FilaCalendario(
            mes=str(fila["MESES"]),
            fecha_procesar_bot=pd.to_datetime(fila["FECHA PROCESAR BOT"], format=self.formato),
            informe_extemporaneo=pd.to_datetime(fila["INFORME EXTEMPORANEO"], format=self.formato),
        )

        try:
            plan = planificar_dia(hoy=datetime.now(), fila=fila_reporte)
        except (CalendarioIncompletoError, ValueError) as exc:
            logger.warning(f"Calendrio incompleto o con invalido: {str(exc)}")
            self._notificar_reportes(exc)  # Se notifica al usuario sobre error por medio del correo
            raise

        if plan.tipo == TipoReporte.CIERRE:
            logger.info("Se ha determinado que el tipo de reporte es CIERRE")
            self._actualizar_reporte_cierre(id_ticket=id_ticket)

        return plan

    def _notificar_reportes(self, exc: Exception) -> None:
        self._contexto_app.notificador.notificar(
            asunto=self._config.NOTIFICACION_ERROR_REPORTE,
            detalles=f"{self._config.MENSAJE_NOTIFICACION_ERROR_REPORTE} {str(exc)}",
            estado="error",
        )

    def _actualizar_reporte_cierre(self, id_ticket: int) -> None:
        query = f"UPDATE {self._esquema}.control_hu SET tipo_reporte = 'CIERRE' WHERE id_ticket = ?"

        cursor = self._db.conectar()
        try:
            cursor.ejecutar(consulta=query, parametros=(id_ticket,))
            cursor.confirmar()
        except Exception as exc:
            msg = "Error actualizando tipo de reporte a CIERRE %s"
            logger.exception(msg, exc)
            raise ErrorRpa(msg) from exc
        finally:
            cursor.cerrar()

    @staticmethod
    def _historias_por_ticket(db: PuertoBaseDatos, esquema: str, id_ticket: int) -> list[str]:
        logger.info("Consultando historias de usuario asociadas al ticket %s", id_ticket)
        query = f"SELECT codigo_hu FROM {esquema}.control_hu WHERE id_ticket = ? AND estado = ?"

        try:
            resultado = db.seleccionar(consulta=query, parametros=(id_ticket, 0))
            historias = [str(row[0]) for row in (resultado or [])]
            return historias
        except Exception as exc:
            msg = "Error realizando consulta historias usuario %s %s"
            logger.exception(msg, id_ticket, exc)
            raise ErrorRpa(msg) from exc

    def _historias_activas(
        self, db: PuertoBaseDatos, esquema: str, config: ConfiguracionApp, id_ticket: int
    ) -> list[str]:
        # Consulta el estado actual de las historias de usuario activas
        logger.info("Realizando consulta de historias de usuario activas")
        try:
            historias_por_ticket = self._historias_por_ticket(db, esquema, id_ticket)
            historias_en_db = self._validar_historias_en_db(id_ticket)

            if not historias_por_ticket and not historias_en_db:
                historias = config.HISTORIAS_ACTIVAS
                self._utilsdb.configurar_hu_por_ticket(id_ticket, historias)
                return historias

            return historias_por_ticket
        except Exception as exc:
            logger.exception("Error realizando la consulta de historias de usuario activas %s", exc)
            raise ErrorRpa("Error realizando la obtención de historias de usuario activas") from exc

    def _validar_historias_en_db(self, id_ticket: int) -> int:
        # Validar si las historias de usuario activas están presentes en la base de datos
        logger.info("Validando historias de usuario activas en la base de datos")
        query = f"""SELECT CASE 
        WHEN EXISTS(	
            SELECT 1
            FROM {self._esquema}.control_hu ch 
            WHERE ch.id_ticket = ?
        )
        THEN 1
        ELSE 0
        END AS historias_ingresadas;
        """

        try:
            resultado = self._db.seleccionar(consulta=query, parametros=(id_ticket,))
            if not resultado or not isinstance(resultado[0][0], int):
                raise ValueError("Error validando historias de usuario activas en la base de datos")

            return resultado[0][0]
        except Exception as exc:
            msg = "Error realizando validación HU activas en la base de datos %s"
            logger.exception(msg, exc)
            raise ErrorRpa(msg) from exc

    def _buscar_ticket_activo(self) -> int | None:
        query = f"""
        SELECT id_ticket
        FROM {self._esquema}.ticket_insumo
        WHERE estado = ?
        AND DATEDIFF(HOUR, fecha_creacion, GETDATE()) < ?
        AND tipo_reporte <> 'EXTEMPORANEO'
        ORDER BY fecha_creacion DESC
        """

        try:
            logger.info("Buscando ticket de insumo activo")
            resultado = self._db.seleccionar(
                consulta=query, parametros=(0, self._config.HORAS_CONSULTA_TICKET)
            )
            if resultado and isinstance(resultado[0][0], int):
                return resultado[0][0]
            return None
        except Exception as exc:
            logger.exception("Error realizando la consulta de ticket de insumo %s", exc)
            raise ErrorRpa("Error realizando la consulta de ticket de insumo %s", str(exc)) from exc

    def _obtener_ticket_insumo(self) -> int:
        try:
            ticket = self._buscar_ticket_activo()  # Ticket de menos de 20 horas activo
            if ticket is not None:
                return ticket

            logger.info("No se encontró un ticket de insumo activo, se procede a crear uno nuevo")
            return self._utilsdb.crear_ticket()  # Crear uno nuevo correspondiente a la máquina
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
