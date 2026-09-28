from app.aplicacion.funciones.transacciones.tx00_general_se16 import TransaccionSE16
from app.dominio.entidades.transaccion import ParametrosTransaccion


class TransaccionRazonSocial(TransaccionSE16):
    TRANSACCION_TABLA = "LFA1"
    COLUMNAS: dict[str, str] = {"LIFNR": "nit", "NAME1": "razon_social"}
    CODIGO_TX = "razon_social"

    def __init__(self, parametros: ParametrosTransaccion) -> None:
        super().__init__(parametros)
        self._consulta = self._query

    @property
    def _query(self) -> str:
        return f"""
        SELECT nit
        FROM {self._config.root.base_datos.esquema}.nit n
        WHERE n.nit NOT IN (SELECT rs.nit
        FROM {self._config.root.base_datos.esquema}.razon_social rs);
        """
