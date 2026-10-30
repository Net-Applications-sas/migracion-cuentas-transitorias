from app.aplicacion.funciones.transacciones.tx00_general_se16 import TransaccionSE16
from app.dominio.entidades.transaccion import ParametrosTransaccion


class TransaccionUsuarioCreacion(TransaccionSE16):
    TRANSACCION_TABLA = "EKKO"
    COLUMNAS: dict[str, str] = {"EBELN": "documento_compras", "ERNAM": "usuario_creacion"}
    CODIGO_TX = "usuario_creacion"

    def __init__(self, parametros: ParametrosTransaccion) -> None:
        super().__init__(parametros)
        self._consulta = self._query

    @property
    def _query(self) -> str:
        return f"""
        SELECT n.documento_compras
        FROM {self._config.root.base_datos.esquema}.nit n
        WHERE n.documento_compras NOT IN (SELECT uc.documento_compras
        FROM {self._config.root.base_datos.esquema}.usuario_creacion uc );
        """
