import logging
from enum import IntEnum, StrEnum
from pathlib import Path

import pandas as pd
from typing_extensions import override

from app.dominio.entidades.transaccion import MesajesErrorSap, ParametrosTransaccion
from app.dominio.puertos.interfaces.transaccion import Transaccion
from app.libreria.excepciones import ErrorRpa
from app.libreria.utils import normalizacion

logger = logging.getLogger(__name__)


class VKey(IntEnum):
    ENTER = 0
    ACEPTAR = 8
    GUARDAR_COMO = 20
    PEGAR_CLIPBOARD = 24


class SelectoresSap(StrEnum):
    CAMPO_TABLA = "wnd[0]/usr/ctxtDATABROWSE-TABLENAME"
    CAMPO_PRINCIPAL = "wnd[0]/usr/btn%_I1_%_APP_%-VALU_PUSH"
    RDIO = "wnd[1]/usr/subSUBSCREEN_STEPLOOP:SAPLSPO5:0150/sub:SAPLSPO5:0150/radSPOPLI-SELFLAG[1,0]"
    BOTON_CONFIRMAR = "wnd[1]/tbar[0]/btn[0]"
    CAMPO_RUTA_EXPORTACION = "wnd[1]/usr/ctxtDY_PATH"
    CAMPO_NOMBRE_EXPORTACION = "wnd[1]/usr/ctxtDY_FILENAME"
    CAMPO_MAX_SELECCION = "wnd[0]/usr/txtMAX_SEL"


class TransaccionDenominacionCompras(Transaccion):
    TRANSACCION_TABLA = "T024E"
    COLUMNAS: dict[str, str] = {"EKORG": "organizacion_compras", "EKOTX": "denominacion_compras"}
    codigo_tx = "denominacion_compras"

    def __init__(self, parametros: ParametrosTransaccion) -> None:
        self._sap = parametros.sap
        self._config = parametros.config
        self._db = parametros.db
        self._ruta_salida: Path = self.get_ruta_salida(self._config)

    @override
    def ejecutar(self) -> Path:
        logger.info("TX denominación compras | transacción=%s", self._config.TRANSACCION_SE)

        self._consultar_orgcompras()
        self._ejecutar_consulta()
        self._exportar_resultado()
        normalizacion(str(self._ruta_salida), list(self.COLUMNAS.keys()), self.COLUMNAS)

        logger.info("TX denominación compras finalizada | archivo=%s", self._ruta_salida)
        return self._ruta_salida

    def _consultar_orgcompras(self) -> None:
        query = f"""
        SELECT n.organizacion_compras 
        FROM {self._config.root.base_datos.esquema}.nit n
        WHERE n.organizacion_compras NOT IN (SELECT dc.organizacion_compras 
        FROM {self._config.root.base_datos.esquema}.denominacion_compras dc)
        """

        try:
            resultado = self._db.seleccionar(query)
            if not resultado:
                logger.warning("No se encontraron resultados para la consulta")
                raise ErrorRpa("No se encontraron resultados para la consulta")

            columna = pd.Series([row[0] for row in resultado], name="org_compras").drop_duplicates()
            columna.to_clipboard(index=False, header=False)
        except Exception as exc:
            msg = "Error realizando la consulta de organizacion_compras en la base de datos"
            logger.error(msg)
            raise ErrorRpa(msg) from exc

    def _ejecutar_consulta(self) -> None:
        logger.debug("Ejecutando consulta de tabla %s en SAP", self.TRANSACCION_TABLA)
        self._sap.iniciar_transaccion(self._config.TRANSACCION_SE)

        if MesajesErrorSap.FALTA_AUTORIZACION in self._sap.obtener_texto_barra_estado().lower():
            logger.error("Falta autorización para ejecutar la transacción SE16N")
            raise ErrorRpa("Usuario no tiene autorización para ejecutar la transacción SE16N")

        self._sap.llenar_campo(SelectoresSap.CAMPO_TABLA, self.TRANSACCION_TABLA)
        self._sap.simular_key(VKey.ENTER)
        self._sap.clic(SelectoresSap.CAMPO_PRINCIPAL)
        self._sap.simular_key(VKey.PEGAR_CLIPBOARD)
        self._sap.simular_key(VKey.ACEPTAR)
        self._sap.llenar_campo(SelectoresSap.CAMPO_MAX_SELECCION, "")
        self._sap.simular_key(VKey.ACEPTAR)

    def _exportar_resultado(self) -> None:
        logger.info("Exportando resultado transacción archivo | archivo=%s", self._ruta_salida)
        if self._ruta_salida.exists():
            logger.info("Archivo salida existe, será sobrescrito | archivo=%s", self._ruta_salida)
            self._ruta_salida.unlink()

        self._sap.simular_key(VKey.GUARDAR_COMO)
        self._sap.seleccionar_radio(SelectoresSap.RDIO)
        self._sap.clic(SelectoresSap.BOTON_CONFIRMAR)
        self._sap.llenar_campo(SelectoresSap.CAMPO_RUTA_EXPORTACION, str(self._ruta_salida.parent))
        self._sap.llenar_campo(SelectoresSap.CAMPO_NOMBRE_EXPORTACION, self._ruta_salida.name)
        self._sap.clic(SelectoresSap.BOTON_CONFIRMAR)
