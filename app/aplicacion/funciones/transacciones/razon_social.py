import logging
from enum import IntEnum, StrEnum
from pathlib import Path

import pandas as pd
from typing_extensions import override

from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.transaccion import MesajesErrorSap, ParametrosTransaccion
from app.dominio.puertos.interfaces.transaccion import Transaccion
from app.libreria.excepciones import ErrorRpa
from app.libreria.utils import normalizar_datatx

logger = logging.getLogger(__name__)


class VKey(IntEnum):
    ENTER = 0
    ACEPTAR = 8
    GUARDAR_COMO = 20
    PEGAR_CLIPBOARD = 24


class SelectoresSap(StrEnum):
    CAMPO_TABLA = "wnd[0]/usr/ctxtDATABROWSE-TABLENAME"
    CAMPO_RAZON_SOCIAL = "wnd[0]/usr/btn%_I1_%_APP_%-VALU_PUSH"
    RDIO = "wnd[1]/usr/subSUBSCREEN_STEPLOOP:SAPLSPO5:0150/sub:SAPLSPO5:0150/radSPOPLI-SELFLAG[1,0]"
    BOTON_CONFIRMAR = "wnd[1]/tbar[0]/btn[0]"
    CAMPO_RUTA_EXPORTACION = "wnd[1]/usr/ctxtDY_PATH"
    CAMPO_NOMBRE_EXPORTACION = "wnd[1]/usr/ctxtDY_FILENAME"


class TransaccionRazonSocial(Transaccion):
    TRANSACCION_TABLA = "LFA1"
    COLUMNAS: dict[str, str] = {"LIFNR": "nit", "NAME1": "razon_social"}
    codigo_tx = "razon_social"

    def __init__(self, parametros: ParametrosTransaccion) -> None:
        self._sap = parametros.sap
        self._config = parametros.config
        self._utils_db = UtilidadesDB(self._config, parametros.db)
        self._id_ticket = parametros.id_ticket
        self._db = parametros.db
        self._ruta_insumo = parametros.ruta_insumo
        self._ruta_salida: Path = self.get_ruta_salida(self._config)

        # Validar previamente el archivo de salida
        if self._ruta_salida.exists():
            logger.info("Archivo salida existe, será sobrescrito | archivo=%s", self._ruta_salida)
            self._ruta_salida.unlink()

    @override
    def ejecutar(self) -> Path:
        logger.info("Iniciando transacción NIT | transacción=%s", self._config.TRANSACCION_SE)
        logger.debug("Leyendo documentos de compra desde %s", self._ruta_insumo)

        self._consultar_nit()
        self._ejecutar_consulta()
        self._exportar_resultado()
        normalizar_datatx(str(self._ruta_salida), list(self.COLUMNAS.keys()), self.COLUMNAS)

        logger.info("Transacción NIT finalizada | archivo=%s", self.get_ruta_salida)
        return self._ruta_salida

    def _consultar_nit(self) -> None:
        query = f"""
        SELECT nit
        FROM {self._config.root.base_datos.esquema}.nit n
        WHERE n.nit NOT IN (SELECT rs.nit
        FROM {self._config.root.base_datos.esquema}.razon_social rs);
        """

        try:
            resultado = self._db.seleccionar(query)
            if not resultado:
                logger.warning("No se encontraron resultados para la consulta de NIT")
                raise ErrorRpa("No se encontraron resultados para la consulta de NIT")

            columna = pd.Series([row[0] for row in resultado], name="nit").drop_duplicates()
            columna.to_clipboard(index=False, header=False)
        except Exception as exc:
            msg = "Error realizando la consulta de NIT en la base de datos"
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
        self._sap.clic(SelectoresSap.CAMPO_RAZON_SOCIAL)
        self._sap.simular_key(VKey.PEGAR_CLIPBOARD)
        self._sap.simular_key(VKey.ACEPTAR)
        self._sap.simular_key(VKey.ACEPTAR)

    def _exportar_resultado(self) -> None:
        self._sap.simular_key(VKey.GUARDAR_COMO)
        self._sap.seleccionar_radio(SelectoresSap.RDIO)
        self._sap.clic(SelectoresSap.BOTON_CONFIRMAR)
        self._sap.llenar_campo(SelectoresSap.CAMPO_RUTA_EXPORTACION, str(self._ruta_salida.parent))
        self._sap.llenar_campo(SelectoresSap.CAMPO_NOMBRE_EXPORTACION, self._ruta_salida.name)
        self._sap.clic(SelectoresSap.BOTON_CONFIRMAR)
