from app.aplicacion.funciones.transacciones.tx00_general_se16 import TransaccionSE16
from app.dominio.entidades.transaccion import ParametrosTransaccion


class TransaccionLogisticoCompras(TransaccionSE16):
    TRANSACCION_TABLA = "EKPO"
    COLUMNAS: dict[str, str] = {"EBELN": "documento_compras", "WERKS": "logistico_compras"}
    CODIGO_TX = "logistico_compras"

    def __init__(self, parametros: ParametrosTransaccion) -> None:
        super().__init__(parametros)
        self._consulta = self._query

    @property
    def _query(self) -> str:
        return f"""
        SELECT n.documento_compras
        FROM {self._config.root.base_datos.esquema}.nit n
        WHERE n.documento_compras NOT IN (SELECT lc.documento_compras
        FROM {self._config.root.base_datos.esquema}.logistico_compras lc )
        """
