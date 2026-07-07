"""Configuración del logger a nivel del sistema, para que pueda ser utilizado
en cualquier parte del proyecto"""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Literal

logger_type = Literal["DEBUG", "INFO", "WARNING", "ERROR"]


def setup_logging(log_dir: Path, level: logger_type = "DEBUG") -> None:
    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s: | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Configura el file handler customizado para escribir en archivos diarios
    file_handler = DailyFileHangler(log_dir=log_dir)
    file_handler.setFormatter(fmt)

    # Configura el console handler para escribir en la consola
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(fmt)

    # Inyecta los handles en el logger raíz
    root = logging.getLogger()
    root.setLevel(level)
    root.addHandler(file_handler)
    root.addHandler(console_handler)


## CREA UN NUEVO HANDLER PRESONALIZADO PARA PODER UTILIZAR EL ESTANDAR GENERAL
class DailyFileHangler(logging.FileHandler):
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
        computer_name = os.environ.get("COMPUTERNAME", "UNKNOWN")
        username = os.environ.get("USERNAME", "UNKNOWN")
        return (
            self.log_dir / f"LOG_{computer_name.upper()}_{username.upper()}_{date}.log"
        )


# ülizado para probar la configuración del logger
if __name__ == "__main__":
    test_log_dir = Path("C:\\NetApplications\\migracion-rpa-cuentas-transitorias\\logs")
    root_logger = logging.getLogger()

    setup_logging(test_log_dir, level="DEBUG")

    test_logger = logging.getLogger(__name__)
    test_logger.info("Prueba de logging_config ejecutada correctamente")
