from logging import getLogger
from pathlib import Path

import pandas as pd

from app.dominio.configuracion import ConfiguracionApp
from app.libreria.excepciones import ErrorReporteTransitoriaNoEncontrado

logger = getLogger(__name__)


class DepurarReporteTransitoria:
    def __init__(self, reporte_transitoria: Path, reporte: str, config: ConfiguracionApp) -> None:
        self._reporte = reporte_transitoria
        self._nombre_reporte = reporte
        self._config = config

    def depurar_reporte_transitoria(self) -> Path:
        """Depura el reporte de transitoria descargado: valida su existencia,
        normaliza el separador del CSV, elimina filas y columnas innecesarias,
        completa tipos de datos y guarda el resultado en Excel.

        Returns:
            Path: ruta del archivo Excel depurado generado en la carpeta temporal.

        Raises:
            ErrorReporteTransitoriaNoEncontrado: si el reporte no existe en la
                ruta local.
        """
        if not self._reporte.exists():
            logger.warning("Reporte transitoria no encontralo localmente %s", self._reporte.name)
            raise ErrorReporteTransitoriaNoEncontrado(f"Ruta reporte {self._reporte}")

        self._normalizar_separador(self._reporte)  # Elimina caracteres que pueden parecer columnas
        reporte = self._leer_archivo(self._reporte)
        reporte_limpio = self._eliminar_filas_y_columnas_innecesarias(df=reporte)
        reporte = self._completar_tipos_de_datos(df=reporte_limpio)

        ruta = Path(self._config.FOLDER_LOCAL) / self._config.RUTA_TEMPORALES / self._nombre_reporte
        reporte.to_excel(
            ruta,
            sheet_name=self._config.NOMBRE_HOJA_REPORTE_LIMPIO,
            index=False,
            engine="xlsxwriter",
        )

        logger.info("Archivo temporal depurado correctamente %s", ruta)
        return ruta  # Objeto tipo Path con la ubicación del archivo depurado

    # Sub-metodos necesarios para la limpiexa necesaria del archivo
    @staticmethod
    def _normalizar_separador(ruta: Path) -> None:
        # Normaliza el separador del archivo CSV para evitar problemas de lectura
        raw = ruta.read_bytes()
        if not raw.strip():
            logger.warning("El archivo CSV está vacío | archivo=%s", ruta)
            raise ValueError(f"El archivo {ruta} está vacío")
        raw = raw.replace(b'","', b",")
        ruta.write_bytes(raw)

    @staticmethod
    def _completar_tipos_de_datos(df: pd.DataFrame) -> pd.DataFrame:
        # Eliminar la primera fila
        valor_total = df["Importe en ML"].iloc[0]
        df = df.drop(index=0).reset_index(drop=True)
        df.loc[0, "TotalImporteEnML"] = valor_total
        df["ITEM"] = pd.to_numeric(df["ITEM"], errors="coerce")  # Corregir tipo de dato en col ITEM
        return df

    @staticmethod
    def _eliminar_filas_y_columnas_innecesarias(df: pd.DataFrame) -> pd.DataFrame:
        # Crear mascara para filtrar el reporte
        mask = df["Pos"].astype(str).str.strip().eq("Pos") & df["Año"].astype(str).str.contains(
            "Año|Ano", case=False, na=False
        )
        df = df[~mask].copy()

        # Complementar campos vacios de posición
        df = df.dropna(how="all")
        df = df.rename(columns={"Unnamed: 4": "ITEM"})
        df = df.rename(columns={"Usuario": "usuario_ingreso"})
        df["ITEM"] = df["ITEM"].fillna(df["Pos"])
        df.drop(columns=["Pos"], inplace=True)  # Elimina la columna de posición no necesaria

        original = df["Importe en ML"].astype(str).str.replace(r"\s", "", regex=True)
        df["Importe en ML"] = pd.to_numeric(original, errors="coerce")
        return df.sort_values(by=["Importe en ML"], ascending=True).reset_index(drop=True)

    def _leer_archivo(self, ruta: Path) -> pd.DataFrame:
        return pd.read_csv(
            ruta,
            sep="\t",
            encoding="latin1",
            skiprows=self._config.FILAS_NO_NECESARIAS_REPORTE,
            usecols=self._config.COLUMNAS_REPORTE_TRANSITORIA,
            skipinitialspace=True,
        )
