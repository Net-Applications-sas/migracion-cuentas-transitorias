"""Este modulo se encarga de obtner los correos iniciales para reaizar la notificación a los
diferentes usuarios.
Parametros: - cofiguraciones
Retorna: - tupla con correos parametrizados para notificación
"""

from pathlib import Path

import pandas as pd

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.correo import TiposDestinatarios


def obtener_correos_notificacion(config: ConfiguracionApp) -> TiposDestinatarios:
    """Consulta en el archivo de insumos la hoja de correos para obtener los correos de los usuarios
    interesados.

    Args:
        config (ConfiguracionApp): configuración de la aplicación con la ruta
            del insumo y el nombre de la hoja de correos.

    Returns:
        TiposDestinatarios: listas de correos clasificadas por destino
        (negocio, soporte RPA y copias).
    """
    archivo_insumos = Path(config.RUTA_INPUT) / f"{config.NOMBRE_INSUMO}.xlsx"
    df = pd.read_excel(archivo_insumos, sheet_name=config.NOMBRE_HOJA_CORREOS, engine="calamine")

    negocio = (
        df["correo"]
        .loc[((df["tipo_notificacion"] == "TO") & (df["negocio"] == "NEGOCIO"))]
        .dropna()
        .tolist()
    )
    soporte = (
        df["correo"]
        .loc[(df["tipo_notificacion"] == "TO") & (df["negocio"] == "RPA")]
        .dropna()
        .tolist()
    )
    copia = df["correo"].loc[df["tipo_notificacion"] == "CC"].dropna().tolist()
    return TiposDestinatarios(negocio=negocio, soporte=soporte, copia_negocio=copia)
