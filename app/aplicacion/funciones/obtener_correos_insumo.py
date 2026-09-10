"""Este modulo se encarga de obtner los correos iniciales para reaizar la notificación a los
diferentes usuarios

Parametros: - cofiguraciones
Retorna: - tupla con correos parametrizados para notificación
"""

from pathlib import Path

import pandas as pd

from app.dominio.configuracion import ConfiguracionApp


def obtener_correos_notificacion(config: ConfiguracionApp) -> tuple[list[str], list[str]]:
    """Consulta en el archivo de insumos la hoja de correos para obtener los correos de los usuarios
    interesados

    Retorna: una tupa con las listas de los correos de los usuariospara la notificación
    """
    archivo_insumos = Path(config.RUTA_INPUT) / f"{config.NOMBRE_INSUMO}.xlsx"
    df = pd.read_excel(archivo_insumos, sheet_name=config.NOMBRE_HOJA_CORREOS, engine="openpyxl")

    to = df["correo"].loc[df["tipo_notificacion"] == "TO"].dropna().tolist()
    cc = df["correo"].loc[df["tipo_notificacion"] == "CC"].dropna().tolist()
    return to, cc
