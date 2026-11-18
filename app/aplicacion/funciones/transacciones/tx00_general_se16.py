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
    CERRAR = 15


class SelectoresSap(StrEnum):
    CAMPO_TABLA = "wnd[0]/usr/ctxtDATABROWSE-TABLENAME"
    SELECCION_MULTIPLE = "wnd[0]/usr/btn%_I1_%_APP_%-VALU_PUSH"
    RDIO = "wnd[1]/usr/subSUBSCREEN_STEPLOOP:SAPLSPO5:0150/sub:SAPLSPO5:0150/radSPOPLI-SELFLAG[1,0]"
    BOTON_CONFIRMAR = "wnd[1]/tbar[0]/btn[0]"
    CAMPO_RUTA_EXPORTACION = "wnd[1]/usr/ctxtDY_PATH"
    CAMPO_NOMBRE_EXPORTACION = "wnd[1]/usr/ctxtDY_FILENAME"
    CAMPO_MAX_SELECCION = "wnd[0]/usr/txtMAX_SEL"


class TransaccionSE16(Transaccion):
    COLUMNAS: dict[str, str]
    TRANSACCION_TABLA: str
    CODIGO_TX: str

    def __init__(self, parametros: ParametrosTransaccion, query: str | None = None) -> None:
        self._sap = parametros.sap
        self._config = parametros.config
        self._db = parametros.db
        self._ruta_salida: Path = self.get_ruta_salida(self._config)
        self._consulta = query

    @override
    def ejecutar(self) -> Path | None:
        """Ejecuta la transacción SE16: consulta la BD, copia los resultados al
        portapapeles, realiza la selección múltiple en SAP, exporta el CSV a la
        ruta temporal y normaliza el archivo para el bulk insert.

        Returns:
            Path | None: ruta del archivo CSV normalizado generado, o None si
            no hay datos para ejecutar la transacción.

        Raises:
            ErrorRpa: si falla la consulta en la base de datos o falta
                autorización en SAP.
        """
        hay_consulta = self._preparar_consulta()
        if not hay_consulta:
            logger.warning("No se ejecutará la transacción %s por falta de datos", self.CODIGO_TX)
            return None

        self._ejecutar_consulta()
        self._exportar_resultado()
        normalizacion(str(self._ruta_salida), list(self.COLUMNAS.keys()), self.COLUMNAS)

        return self._ruta_salida

    def _preparar_consulta(self) -> bool:
        if self._consulta is None:
            logger.info("La consulta no fue proporcionada para la transacción %s", self.CODIGO_TX)
            return False

        try:
            resultado = self._db.seleccionar(self._consulta)
            if not resultado:
                logger.warning("No se encontraron resultados de la consulta en la base de datos")
                logger.warning("No se va a realizar gestión en SAP para la transacción %s")
                return False

            columna = pd.Series([row[0] for row in resultado]).drop_duplicates()
            columna.to_clipboard(index=False, header=False)
            return True
        except Exception as exc:
            msg = "Error realizando la consulta en la base de datos"
            logger.error(msg)
            raise ErrorRpa(msg) from exc

    def _validar_autorizacion(self) -> None:
        if MesajesErrorSap.FALTA_AUTORIZACION in self._sap.obtener_texto_barra_estado().lower():
            logger.error("Falta autorización para ejecutar la transacción SE16N")
            raise ErrorRpa("Usuario no tiene autorización para ejecutar la transacción SE16N")

    def _ejecutar_consulta(self) -> None:
        self._sap.iniciar_transaccion(self._config.TRANSACCION_SE)
        self._validar_autorizacion()

        self._sap.llenar_campo(SelectoresSap.CAMPO_TABLA, self.TRANSACCION_TABLA)
        self._sap.simular_key(VKey.ENTER)
        self._sap.clic(SelectoresSap.SELECCION_MULTIPLE)
        self._sap.simular_key(VKey.PEGAR_CLIPBOARD)
        self._sap.simular_key(VKey.ACEPTAR)
        self._sap.llenar_campo(SelectoresSap.CAMPO_MAX_SELECCION, "")
        self._sap.simular_key(VKey.ACEPTAR)

    def _exportar_resultado(self) -> None:
        if self._ruta_salida.exists():
            self._ruta_salida.unlink()

        self._sap.simular_key(VKey.GUARDAR_COMO)
        self._sap.seleccionar_radio(SelectoresSap.RDIO)
        self._sap.clic(SelectoresSap.BOTON_CONFIRMAR)
        self._sap.llenar_campo(SelectoresSap.CAMPO_RUTA_EXPORTACION, str(self._ruta_salida.parent))
        self._sap.llenar_campo(SelectoresSap.CAMPO_NOMBRE_EXPORTACION, self._ruta_salida.name)
        self._sap.clic(SelectoresSap.BOTON_CONFIRMAR)
