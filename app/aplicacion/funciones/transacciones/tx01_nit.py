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

    def _preparar_consulta(self) -> None:
        data = leer_archivo_excel(
            ruta=str(self._ruta_insumo),
            hoja=self._config.NOMBRE_HOJA_REPORTE_LIMPIO,
            columnas=self.COLUMNAS_DOCUMENTO,
        )
        if data.empty:
            raise ErrorRpa("No se encontraron documentos de compra en el archivo de insumo")

        data.to_clipboard(index=False, header=False)
