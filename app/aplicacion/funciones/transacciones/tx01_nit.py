import pandas as pd

from app.aplicacion.funciones.transacciones.tx00_general_se16 import TransaccionSE16
from app.dominio.entidades.transaccion import ParametrosTransaccion
from app.libreria.excepciones import ErrorRpa
from app.libreria.utils import leer_archivo_excel


class TransaccionNIT(TransaccionSE16):
    TRANSACCION_TABLA = "EKKO"
    COLUMNAS = {"EBELN": "documento_compras", "LIFNR": "nit", "EKORG": "organizacion_compras"}
    COLUMNAS_DOCUMENTO = ["Doc.compr."]
    CODIGO_TX = "nit"

    def __init__(self, parametros: ParametrosTransaccion) -> None:
        super().__init__(parametros)
        self._ruta_insumo = parametros.ruta_insumo

    @property
    def _query(self) -> str:
        return f"SELECT n.documento_compras FROM {self._config.root.base_datos.esquema}.nit n "

    def _preparar_consulta(self) -> bool:
        data = self._consultar_registros_archivo()
        if data.empty:
            raise ErrorRpa("No se encontraron documentos de compra en el archivo de insumo")

        registros_db: list = self._consultar_registros_bases_datos()
        data = data[~data[self.COLUMNAS_DOCUMENTO[0]].astype(str).isin(registros_db)]
        data.to_clipboard(index=False, header=False)
        return True

    def _consultar_registros_bases_datos(self) -> list[str]:
        resultado = self._db.seleccionar(self._query)
        return [str(row[0]) for row in resultado or []]

    def _consultar_registros_archivo(self) -> pd.DataFrame | pd.Series:
        data = leer_archivo_excel(
            ruta=str(self._ruta_insumo),
            hoja=self._config.NOMBRE_HOJA_REPORTE_LIMPIO,
            columnas=self.COLUMNAS_DOCUMENTO,
        )
        return data
