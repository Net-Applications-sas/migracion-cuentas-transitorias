"""Configura el logger del sistema para todo el proyecto."""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Literal

import pyautogui

TipoLogger = Literal["DEBUG", "INFO", "WARNING", "ERROR"]

logger = logging.getLogger(__name__)


def configurar_logging(
    auditoria: Path, capturas_pantalla: Path, nivel: TipoLogger = "DEBUG"
) -> None:
    """Configura el logging raíz del sistema: logger con captura de pantalla,
    archivo de log diario y nivel de verbosity.

    Args:
        auditoria (Path): directorio donde se escriben los archivos de log diarios.
        capturas_pantalla (Path): directorio donde se guardan las capturas de
            pantalla tomadas en errores.
        nivel (TipoLogger): nivel de logging para el logger raíz
            (DEBUG, INFO, WARNING o ERROR).

    Returns:
        None: no retorna ningún valor.
    """
    formato = FormateadorUnaLinea(
        "%(asctime)s | %(levelname)s | %(name)s: | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    nombre_equipo = os.environ.get("COMPUTERNAME", "UNKNOWN")
    nombre_usuario = os.environ.get("USERNAME", "UNKNOWN")
    ManejadorArchivoDiario.nombre_equipo = nombre_equipo.upper()
    ManejadorArchivoDiario.nombre_usuario = nombre_usuario.upper()
    LoggerCaptura.nombre_equipo = nombre_equipo.upper()
    LoggerCaptura.nombre_usuario = nombre_usuario.upper()

    logging.setLoggerClass(LoggerCaptura)
    _actualizar_loggers_existentes()
    LoggerCaptura.directorio_capturas = capturas_pantalla

    manejador_archivo = ManejadorArchivoDiario(directorio_logs=auditoria)
    manejador_archivo.setFormatter(formato)

    raiz = logging.getLogger()
    raiz.handlers.clear()
    raiz.setLevel(nivel)
    raiz.addHandler(manejador_archivo)

    # Se omiten los logs de librerías externas para evitar ruido en la salida de logs
    logging.getLogger("exchangelib").setLevel(logging.WARNING)
    logging.getLogger("requests_oauthlib").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logger.info("Logging configurado con nivel %s", nivel)


def _actualizar_loggers_existentes() -> None:
    """Aplica la clase configurada a loggers creados antes del arranque."""
    for logger_existente in logging.Logger.manager.loggerDict.values():
        if isinstance(logger_existente, logging.Logger) and not isinstance(
            logger_existente, LoggerCaptura
        ):
            logger_existente.__class__ = LoggerCaptura


class FormateadorUnaLinea(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        """Da formato al registro de log en una sola línea, reemplazando los
        saltos de línea del mensaje por el separador " | ".

        Args:
            record (logging.LogRecord): registro de log a formatear.

        Returns:
            str: mensaje formateado en una sola línea.
        """
        mensaje = record.getMessage()
        record.msg = mensaje.replace("\n", " | ").replace("\r", "")
        record.args = None
        return super().format(record)


class LoggerCaptura(logging.Logger):
    """Logger personalizado: cada vez que se llama a `.error(...)`, toma
    automáticamente una captura de pantalla, la guarda en `directorio_capturas` y retorna
    la ruta (Path) del archivo PNG generado.

    `directorio_capturas` es un atributo de CLASE (no de instancia), por lo que
    se configura una única vez en `configurar_logging()` y todos los loggers
    creados con `logging.getLogger(...)` lo comparten automáticamente.
    """

    directorio_capturas: Path | None = None
    nombre_equipo: str | None = None
    nombre_usuario: str | None = None

    def error(self, msg, *args, **kwargs) -> Path | None:  # type: ignore[override]
        """Registra un mensaje de error y toma automáticamente una captura de
        pantalla, agregando su ruta al mensaje y retornándola al llamador.

        Args:
            msg (str): mensaje de error a registrar.
            *args (Any): argumentos posicionales para el formato del mensaje.
            **kwargs (Any): argumentos con nombre para el formato del mensaje.

        Returns:
            Path | None: ruta de la captura de pantalla generada, o None si
            no hay directorio de capturas configurado o la captura falló.
        """
        ruta_captura: Path | None = None

        if self.directorio_capturas is not None:
            ruta_captura = self._tomar_captura()
            if ruta_captura is not None:
                msg = f"{msg} | Captura: {ruta_captura}"

        # stacklevel=2 hace que el log reporte el archivo/línea de quien
        # llamó a logger.error(...), y no esta línea dentro de la clase.
        kwargs.setdefault("stacklevel", 2)
        super().error(msg, *args, **kwargs)

        return ruta_captura

    def _tomar_captura(self) -> Path | None:
        try:
            if self.directorio_capturas is not None:
                self.directorio_capturas.mkdir(parents=True, exist_ok=True)
                # Ejemplo de nombre: ERROR_20260708_153245.png
                marca_tiempo = datetime.now().strftime("%Y%m%d_%H%M%S")
                ruta_archivo = (
                    self.directorio_capturas
                    / f"ERROR_{self.nombre_equipo}_{self.nombre_usuario}_{marca_tiempo}.png"
                )

                imagen = pyautogui.screenshot()
                imagen.save(ruta_archivo)

                return ruta_archivo
        except Exception as exc:
            # Si la captura falla (ej. sin sesión gráfica activa),
            # no queremos romper el flujo de logging por eso.
            super().warning(f"No se pudo tomar la captura de pantalla: {exc}")
            return None


class ManejadorArchivoDiario(logging.FileHandler):
    nombre_equipo: str | None = None
    nombre_usuario: str | None = None

    def __init__(self, directorio_logs: Path, codificacion: str | None = "utf-8") -> None:
        self.directorio_logs = directorio_logs
        self.directorio_logs.mkdir(parents=True, exist_ok=True)
        self._fecha_actual = self._hoy
        nombre_archivo = self._construir_nombre(self._hoy())
        super().__init__(nombre_archivo, mode="a", encoding=codificacion)

    # Sobrescribe el método emit para cambiar el archivo de log cada día
    def emit(self, record: logging.LogRecord) -> None:
        """Escribe un registro de log, rotando el archivo cuando cambia el día.

        Args:
            record (logging.LogRecord): registro de log a escribir.

        Returns:
            None: no retorna ningún valor.
        """
        hoy = self._hoy()

        if hoy != self._fecha_actual:
            self.acquire()
            try:
                if self.stream:
                    self.stream.close()

                self._fecha_actual = hoy
                self.baseFilename = str(self._construir_nombre(hoy))
                self.stream = self._open()
            finally:
                self.release()

            self.close()
            self.baseFilename = str(self._construir_nombre(hoy))
            self.stream = self._open()
        return super().emit(record)

    def _hoy(self) -> str:
        return datetime.now().strftime("%Y%m%d")

    def _construir_nombre(self, fecha: str) -> Path:
        return self.directorio_logs / f"LOG_{self.nombre_equipo}_{self.nombre_usuario}_{fecha}.log"


# Función especial para ser reutilizada en la obtención del archivo de log actual
def obtener_ruta_log() -> Path | None:
    """Obtiene la ruta del archivo de log diario activo del logger raíz.

    Returns:
        Path | None: ruta del archivo de log configurado en el manejador
        diario, o None si no existe tal manejador.
    """
    raiz = logging.getLogger()
    for manejador in raiz.handlers:
        if isinstance(manejador, ManejadorArchivoDiario):
            return Path(manejador.baseFilename)

    return None
