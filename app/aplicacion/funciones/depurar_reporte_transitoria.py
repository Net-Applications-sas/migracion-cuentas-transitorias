from logging import getLogger
from pathlib import Path

import pandas as pd

from app.dominio.configuracion import ConfiguracionApp
from app.libreria.excepciones import (
    ErrorReporteTransitoriaNoEncontrado,
)

logger = getLogger(__name__)


class DepurarReporteTransitoria:
    def __init__(self, reporte_transitoria: Path, reporte: str, config: ConfiguracionApp) -> None:
        self._reporte = reporte_transitoria
        self._nombre_reporte = reporte
        self._config = config

    def depurar_reporte_transitoria(self) -> Path:
        if not self._reporte.exists():
            logger.warning("Reporte transitoria no encontralo localmente %s", self._reporte.name)
            ErrorReporteTransitoriaNoEncontrado(f"Ruta reporte {self._reporte}")

        reporte = self._leer_archivo(self._reporte)
        reporte_limpio = self._eliminar_filas_no_necesarias(df=reporte)
        ruta_final = Path(self._config.RUTA_TEMPORALES) / self._nombre_reporte
        logger.info("Archivo temporal depurado correctamente %s", ruta_final)
        reporte_limpio.to_excel(ruta_final, self._config.NOMBRE_HOJA_REPORTE_LIMPIO, index=False)
        return ruta_final

    # Sub-metodos necesarios para la limpiexa necesaria del archivo
    @staticmethod
    def _eliminar_filas_no_necesarias(df: pd.DataFrame) -> pd.DataFrame:
        mask = df["Pos"].astype(str).str.strip().eq("Pos") & df["Año"].astype(str).str.contains(
            "Año|Ano", case=False, na=False
        )
        df = df[~mask].copy()
        df = df.dropna(how="all")
        df["Importe en ML"] = pd.to_numeric(df["Importe en ML"], errors="coerce")
        df = df.rename(columns={"Unnamed: 4": "ITEM"})

        return df.sort_values(by=["Importe en ML"], ascending=True).reset_index(drop=True)

    def _leer_archivo(self, ruta: Path) -> pd.DataFrame:
        return pd.read_csv(
            ruta,
            sep="\t",
            encoding="latin1",
            skiprows=self._config.FILAS_NO_NECESARIAS_REPORTE,
            usecols=self._config.COLUMNAS_REPORTE_TRANSITORIA,
        )
