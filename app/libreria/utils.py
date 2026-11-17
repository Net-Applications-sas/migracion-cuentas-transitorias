import codecs
import logging
import shutil
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import psutil
from babel.dates import format_date
from dateutil.relativedelta import relativedelta
from holidays_co import is_holiday_date

logger = logging.getLogger(__name__)


def normalizacion(archivo: str, cols: list[str], mapping: dict[str, str] | None = None) -> None:
    """Normaliza la información del archivo descargado de SAP que viene en csv para insertar."""
    ruta = normalizar_archivo_csv(archivo)
    logger.info("Normalizando archivo NIT | ruta=%s", ruta)
    df = pd.read_csv(
        ruta, skiprows=3, sep="\t", encoding="utf-8", usecols=cols, skipinitialspace=True
    )
    df = df.map(lambda columna: columna.strip() if isinstance(columna, str) else columna)
    df = df.map(
        lambda x: (
            str(int(x))
            if isinstance(x, str) and x.isdigit() or isinstance(x, float) and x.is_integer()
            else x
        )
    )
    df = df.dropna(how="all").drop_duplicates()

    if mapping:
        df = df.rename(columns=mapping)

    df.to_csv(archivo, index=False)
    logger.info("Archivo CSV normalizado | filas=%d", len(df))


def normalizar_archivo_csv(file: str) -> Path:
    logger.info("Eliminando caracteres especiales del archivo CSV | archivo=%s", file)
    shutil.copy(file, f"{file}.bak")  # Crear copia de seguridad del archivo original
    ruta = Path(file)
    raw = ruta.read_bytes()

    if not raw.strip():
        logger.warning("El archivo CSV está vacío | archivo=%s", file)
        raise ValueError(f"El archivo {file} está vacío")

    encoding = detectar_encoding(raw)
    logger.info("Encoding detectado: %s | archivo=%s", encoding, file)

    contenido = raw.decode(encoding)
    contenido = contenido.replace('"', "")

    ruta.write_text(contenido, encoding="utf-8", newline="")
    logger.info("Archivo CSV normalizado y guardado | archivo=%s", file)
    return ruta


def detectar_encoding(raw: bytes) -> str:
    if raw.startswith(codecs.BOM_UTF8):
        return "utf-8-sig"
    if raw.startswith(codecs.BOM_UTF16_LE) or raw.startswith(codecs.BOM_UTF16_BE):
        return "utf-16"

    muestra = raw[:4000]
    if muestra:
        impares, pares = muestra[1::2], muestra[0::2]
        if impares.count(0) > len(impares) * 0.3:
            return "utf-16-le"
        if pares.count(0) > len(pares) * 0.3:
            return "utf-16-be"

    try:
        raw.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        pass

    try:
        raw.decode("cp1252")
        return "cp1252"
    except UnicodeDecodeError:
        return "latin-1"


def leer_archivo_excel(
    ruta: str, hoja: str, columnas: list[str] | None = None
) -> pd.Series | pd.DataFrame:
    """Lee un archivo Excel y devuelve los datos de la hoja especificada como una columna o df.
    Args:
        ruta (str): Ruta del archivo Excel.
        hoja (str): Nombre de la hoja a leer.
        columnas (list[str]): Lista de nombres de columnas a extraer.
    Returns:
        pd.Series | pd.DataFrame: Columna o DataFrame con los datos de la hoja especificada.
    """
    import pandas as pd

    try:
        df = pd.read_excel(ruta, sheet_name=hoja, usecols=columnas, engine="calamine")
        df = df.map(lambda columna: columna.strip() if isinstance(columna, str) else columna)
        df = df.map(
            lambda x: (
                str(int(x))
                if isinstance(x, str) and x.isdigit() or isinstance(x, float) and x.is_integer()
                else x
            )
        )
        return df[columnas].drop_duplicates() if columnas else df
    except Exception as e:
        logger.error("Error al leer el archivo Excel: %s", e)
        raise


def es_dia_habil(fecha: date | None = None) -> bool:
    """Devuelve True si la fecha es un día hábil, False en caso contrario"""
    if fecha is None:
        fecha = datetime.now().date()
    return not is_holiday_date(fecha) and fecha.weekday() < 5


def obtener_nombre_dia(fecha: date | None = None) -> str:
    """Devuelve el nombre del día de la semana para una fecha específica"""
    if fecha is None:
        fecha = datetime.now().date()
    return format_date(fecha, format="EEEE", locale="es").capitalize()


def obtener_nombre_mes(mes_anterior: int = 0) -> str:
    """Devuelve el nombre del mes anterior al actual"""
    fecha_computada = datetime.now() - relativedelta(months=mes_anterior)
    return format_date(fecha_computada, format="MMMM", locale="es").capitalize()


def obtener_proceso(nombre: str) -> int | None:
    """Obtiene el PID del primer proceso cuyo nombre coincida (sin distinción
    de mayúsculas).

    Los procesos a los que no se puede acceder (ej. procesos de otros
    usuarios con permisos restringidos) se omiten y la búsqueda continúa:
    abortar por ellos rompería el login de SAP sin motivo real.
    """
    for proceso in psutil.process_iter(["username", "name", "pid"]):
        try:
            if proceso.info["username"] is not None and proceso.name().lower() == nombre.lower():
                return proceso.info["pid"]
        except psutil.Error:
            continue  # Proceso inaccesible, terminado o en zombie: se omite
        except Exception as exc:
            logger.warning("No se pudo inspeccionar un proceso: %s", exc)
            continue

    return None


def terminar_proceso(pid: int) -> None:
    """Termina el proceso indicado: primero solicita un cierre ordenado y,
    si no responde, lo fuerza. Evita arrancar una nueva instancia mientras
    la anterior sigue viva."""
    try:
        proceso = psutil.Process(pid=pid)
        proceso.terminate()
        try:
            proceso.wait(timeout=5)
        except psutil.TimeoutExpired:
            logger.warning("El proceso %d no respondió a terminate, se fuerza el cierre", pid)
            proceso.kill()
            proceso.wait(timeout=5)

        logging.info("Proceso con PID=%s terminado correctamente", pid)
    except psutil.NoSuchProcess:
        logger.info("El proceso %d ya no existe, nada por terminar", pid)
