import logging
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import psutil
from babel.dates import format_date
from dateutil.relativedelta import relativedelta
from holidays_co import is_holiday_date

logger = logging.getLogger(__name__)


def normalizar_datos_transaccion(
    ruta_archivo: str, cols: list[str], mapping: dict[str, str] | None = None
) -> None:
    """Normaliza la información del archivo descargado de SAP que viene en csv y lo deja listo
    para realizar un bulkinsert."""
    ruta = Path(ruta_archivo)
    logger.info("Normalizando archivo NIT | ruta=%s", ruta)
    df = pd.read_csv(
        ruta,
        skiprows=3,
        sep="\t",
        encoding="latin-1",
        usecols=cols,
        skipinitialspace=True,
        dtype=str,
    )
    df = df.apply(lambda columna: columna.str.strip())
    df = df.dropna(how="all").drop_duplicates()
    if mapping:
        df = df.rename(columns=mapping)

    df.to_csv(ruta_archivo, index=False)
    logger.info("Archivo NIT normalizado | filas=%d", len(df))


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
        df = pd.read_excel(ruta, sheet_name=hoja, usecols=columnas)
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
    """Obtiene el PID del proceso con el nombre especificado"""
    for p in psutil.process_iter(["username", "name", "pid"]):
        try:
            if p.info["username"] is not None and p.name().lower() == nombre.lower():
                return p.info["pid"]
        except Exception as e:
            raise ValueError(f"Error obteniendo el proceso {nombre} para el usuario: {e}") from e

    return None


def terminar_proceso(pid: int) -> None:
    """Termina el proceso indicado después de iterar todos los procesos Actuales
    Args: nombre proceso: string
    Return: None"""
    proceso = psutil.Process(pid=pid)
    proceso.terminate()
    logging.info("Proceso con PID=%s terminado correctamente", pid)
