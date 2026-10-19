from app.aplicacion.funciones.transacciones.tx00_general_se16 import TransaccionSE16
from app.dominio.entidades.transaccion import ParametrosTransaccion


class TransaccionPuntoRecibo(TransaccionSE16):
    TRANSACCION_TABLA = "T001W"
    COLUMNAS: dict[str, str] = {"WERKS": "logistico_compras", "NAME1": "punto_recibo"}
    CODIGO_TX = "punto_recibo"

    def __init__(self, parametros: ParametrosTransaccion) -> None:
        super().__init__(parametros)
        self._consulta = self._query

    @property
    def _query(self) -> str:
        return f"""
        SELECT lc.logistico_compras
        FROM {self._config.root.base_datos.esquema}.logistico_compras lc
        WHERE lc.logistico_compras NOT IN (SELECT pr.logistico_compras
        FROM {self._config.root.base_datos.esquema}.punto_recibo pr)
        AND lc.logistico_compras NOT LIKE '%NO ENCONTRADO%'
        """
