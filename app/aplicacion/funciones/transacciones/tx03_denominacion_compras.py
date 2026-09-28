from app.aplicacion.funciones.transacciones.tx00_general_se16 import TransaccionSE16
from app.dominio.entidades.transaccion import ParametrosTransaccion


class TransaccionDenominacionCompras(TransaccionSE16):
    TRANSACCION_TABLA = "T024E"
    COLUMNAS: dict[str, str] = {"EKORG": "organizacion_compras", "EKOTX": "denominacion_compras"}
    CODIGO_TX = "denominacion_compras"

    def __init__(self, parametros: ParametrosTransaccion) -> None:
        super().__init__(parametros)
        self._consulta = self._query

    @property
    def _query(self) -> str:
        return f"""
        SELECT n.organizacion_compras 
        FROM {self._config.root.base_datos.esquema}.nit n
        WHERE n.organizacion_compras NOT IN (SELECT dc.organizacion_compras 
        FROM {self._config.root.base_datos.esquema}.denominacion_compras dc)
        """
