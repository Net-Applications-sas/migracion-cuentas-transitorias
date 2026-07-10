"""Configuración del logger a nivel del sistema, para que pueda ser utilizado
en cualquier parte del proyecto"""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Literal

import pyautogui

LoggerType = Literal["DEBUG", "INFO", "WARNING", "ERROR"]

logger = logging.getLogger(__name__)


def setup_logging(
    auditoria: Path, screenshots: Path, level: LoggerType = "DEBUG"
) -> None:
    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s: | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    machinename = os.environ.get("COMPUTERNAME", "UNKNOWN")
    username = os.environ.get("USERNAME", "UNKNOWN")
    DailyFileHangler.machinename = machinename.upper()
    DailyFileHangler.username = username.upper()
    LoggingError.machinename = machinename.upper()
    LoggingError.username = username.upper()

    logging.setLoggerClass(LoggingError)
    LoggingError.screenshot_dir = screenshots

    # Configura el file handler customizado para escribir en archivos diarios
    file_handler = DailyFileHangler(log_dir=auditoria)

    file_handler.setFormatter(fmt)

    # Configura el console handler para escribir en la consola
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(fmt)

    # Inyecta los handles en el logger raíz
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(level)
    root.addHandler(file_handler)
    root.addHandler(console_handler)
    logger.info("Logging configurado con nivel %s", level)


class LoggingError(logging.Logger):
    """Logger personalizado: cada vez que se llama a `.error(...)`, toma
    automáticamente un screenshot, lo guarda en `screenshot_dir` y retorna
    la ruta (Path) del archivo PNG generado.

    `screenshot_dir` es un atributo de CLASE (no de instancia), por lo que
    se configura una única vez en `setup_logging()` y todos los loggers
    creados con `logging.getLogger(...)` lo comparten automáticamente.
    """

    screenshot_dir: Path | None = None
    machinename: str | None = None
    username: str | None = None

    def error(self, msg, *args, **kwargs) -> Path | None:  # type: ignore[override]
        screenshot_path: Path | None = None

        if self.screenshot_dir is not None:
            screenshot_path = self._take_screenshot()
            if screenshot_path is not None:
                msg = f"{msg} | Screenshot: {screenshot_path}"

        # stacklevel=2 hace que el log reporte el archivo/línea de quien
        # llamó a logger.error(...), y no esta línea dentro de la clase.
        kwargs.setdefault("stacklevel", 2)
        super().error(msg, *args, **kwargs)

        return screenshot_path

    def _take_screenshot(self) -> Path | None:
        try:
            if self.screenshot_dir is not None:
                self.screenshot_dir.mkdir(parents=True, exist_ok=True)
                # Ejemplo de nombre: ERROR_20260708_153245.png
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filepath = (
                    self.screenshot_dir
                    / f"ERROR_{self.machinename}_{self.username}_{timestamp}.png"
                )

                image = pyautogui.screenshot()
                image.save(filepath)

                return filepath
        except Exception as exc:
            # Si el screenshot falla (ej. sin sesión gráfica activa),
            # no queremos romper el flujo de logging por eso.
            super().warning(f"No se pudo tomar el screenshot de error: {exc}")
            return None


## CREA UN NUEVO HANDLER PRESONALIZADO PARA PODER UTILIZAR EL ESTANDAR GENERAL
class DailyFileHangler(logging.FileHandler):
    machinename: str | None = None
    username: str | None = None

    def __init__(self, log_dir: Path, encoding: str | None = "utf-8") -> None:
        self.log_dir = log_dir
        self.log_dir.mkdir(parents=True, exist_ok=True)  # Crear si no existe

        self.__current_date = self.__today
        # Following this format: LOG_COMPUTERNAME_USERNAME_YYYY-MM-DD.log
        filename = self.__build_filename(self.__today())
        super().__init__(filename, mode="a", encoding=encoding)

    # Sobre escribir el métoddo emit para cambiar el archivo de log cada día
    # El metodo pincipal de los handlers es emit, que es el que se encarga de
    # escribir en el archivo de log y se ejecuta cada vez que se hace un log.algo
    def emit(self, record: logging.LogRecord) -> None:
        today = self.__today()

        if today != self.__current_date:
            # Bloquea el hilo del handler para evitar conflictos de escritura
            self.acquire()
            try:
                # Cierra el archivo actual y abre uno nuevo con la fecha actual
                if self.stream:
                    self.stream.close()

                self.__current_date = today
                self.baseFilename = str(self.__build_filename(today))
                self.stream = self._open()
            finally:
                self.release()

            self.close()
            self.baseFilename = str(self.__build_filename(today))
            self.stream = self._open()
        return super().emit(record)

    def __today(self) -> str:
        return datetime.now().strftime("%Y%m%d")

    def __build_filename(self, date: str) -> Path:
        return self.log_dir / f"LOG_{self.machinename}_{self.username}_{date}.log"


# ülizado para probar la configuración del logger
if __name__ == "__main__":
    root = Path("C:\\NetApplications\\migracion-rpa-cuentas-transitorias\\logs")
    audi = root / "logs_auditoria"
    screen = root / "screenshots"
    root_logger = logging.getLogger()

    setup_logging(auditoria=audi, screenshots=screen)
    # Crea un logger diferente después de configurarlo
    test_logger = logging.getLogger("__name__")
    test_logger.info("Prueba de logging_config ejecutada correctamente")
    img = test_logger.error("Error")
