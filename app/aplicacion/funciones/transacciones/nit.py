import json
import logging
from enum import IntEnum, StrEnum
from pathlib import Path

from typing_extensions import override

from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.transaccion import ParametrosTransaccion
from app.dominio.puertos.interfaces.transaccion import Transaccion
from app.libreria.excepciones import ErrorRpa
from app.libreria.utils import leer_archivo_excel, normalizar_datos_transaccion

logger = logging.getLogger(__name__)


# Configuración de constantes y variables locales
class VKey(IntEnum):
    ENTER = 0
    CERRAR = 15
    GUARDAR_COMO = 20
    PEGAR_CLIPBOARD = 24


class MesajesErrorSap(StrEnum):
    FALTA_AUTORIZACION = "falta autorización"


class SelectoresSap(StrEnum):
    CAMPO_TABLA = "wnd[0]/usr/ctxtDATABROWSE-TABLENAME"
    BOTON_SELECCION_MULTIPLE = "wnd[0]/usr/btn%_I1_%_APP_%-VALU_PUSH"
    BOTON_CONFIRMAR = "wnd[1]/tbar[0]/btn[0]"
    BOTON_EJECUTAR_SELECCION = "wnd[1]/tbar[0]/btn[8]"
    CAMPO_MAX_SELECCION = "wnd[0]/usr/txtMAX_SEL"
    BOTON_EJECUTAR = "wnd[0]/tbar[1]/btn[8]"
    RADIO_EXPORTAR_ARCHIVO = (
        "wnd[1]/usr/subSUBSCREEN_STEPLOOP:SAPLSPO5:0150/sub:SAPLSPO5:0150/radSPOPLI-SELFLAG[1,0]"
    )
    CAMPO_RUTA_EXPORTACION = "wnd[1]/usr/ctxtDY_PATH"
    CAMPO_NOMBRE_EXPORTACION = "wnd[1]/usr/ctxtDY_FILENAME"


class TransaccionNIT(Transaccion):
    TRANSACCION_TABLA = "EKKO"
    COLUMNAS_DOCUMENTO = ["Doc.compr."]
    COLUMNAS = {"EBELN": "documento_compras", "LIFNR": "nit", "EKORG": "organizacion_compras"}

    def __init__(self, parametros: ParametrosTransaccion) -> None:
        self._sap = parametros.sap
        self._config = parametros.config
        self._utilsdb = UtilidadesDB(self._config, parametros.db)
        self._id_ticket = parametros.id_ticket

        if self._ruta_salida.exists():
            logger.info("Archivo salida existe, será sobrescrito | archivo=%s", self._ruta_salida)
            self._ruta_salida.unlink()

    @override
    def ejecutar(self) -> Path:
        ruta_insumo = self._ruta_insumo()
        logger.info("Iniciando transacción NIT | transacción=%s", self._config.TRANSACCION_SE)
        logger.debug("Leyendo documentos de compra desde %s", ruta_insumo)

        doc_compras = leer_archivo_excel(
            str(ruta_insumo), self._config.NOMBRE_HOJA_REPORTE_LIMPIO, self.COLUMNAS_DOCUMENTO
        )
        doc_compras.to_clipboard(index=False, header=False)
        self._ejecutar_consulta()
        self._exportar_resultado()
        normalizar_datos_transaccion(
            str(self._ruta_salida), list(self.COLUMNAS.keys()), self.COLUMNAS
        )
        logger.info("Transacción NIT finalizada | archivo=%s", self._ruta_salida)
        return self._ruta_salida

    @override
    def finalizar(self) -> None:
        logger.info("Finalizando transacción NIT | transacción=%s", self._config.TRANSACCION_SE)
        self._sap.simular_key(VKey.CERRAR)

    def _ruta_insumo(self) -> Path:
        respuesta = self._utilsdb.obtener_contexto_hu(cod_hu="HU03", id_ticket=self._id_ticket)
        contexto = json.loads(respuesta or "{}")

        if not contexto.get("depuracion") or not contexto["depuracion"].get("ruta"):
            raise ErrorRpa("Contexto de HU03 no contiene la ruta del archivo de insumo")

        return Path(contexto["depuracion"]["ruta"])

    @property
    def _ruta_salida(self) -> Path:
        ruta_temporal = Path(self._config.FOLDER_LOCAL) / Path(self._config.RUTA_TEMPORALES)
        return ruta_temporal / self._config.NOMBRE_ARCHIVO_SALIDA

    def _ejecutar_consulta(self) -> None:
        logger.debug("Ejecutando consulta de tabla %s en SAP", self.TRANSACCION_TABLA)
        self._sap.iniciar_transaccion(self._config.TRANSACCION_SE)

        if MesajesErrorSap.FALTA_AUTORIZACION in self._sap.obtener_texto_barra_estado().lower():
            logger.error("Falta autorización para ejecutar la transacción SE16N")
            raise ErrorRpa("Usuario no tiene autorización para ejecutar la transacción SE16N")

        self._sap.llenar_campo(SelectoresSap.CAMPO_TABLA, self.TRANSACCION_TABLA)
        self._sap.simular_key(VKey.ENTER)
        self._sap.clic(SelectoresSap.BOTON_SELECCION_MULTIPLE)
        self._sap.simular_key(VKey.PEGAR_CLIPBOARD)
        # self._sap.clic(SelectoresSap.BOTON_CONFIRMAR)
        self._sap.clic(SelectoresSap.BOTON_EJECUTAR_SELECCION)
        self._sap.llenar_campo(SelectoresSap.CAMPO_MAX_SELECCION, "")
        self._sap.clic(SelectoresSap.BOTON_EJECUTAR)
        self._sap.simular_key(VKey.GUARDAR_COMO)

    def _exportar_resultado(self) -> None:
        logger.debug("Exportando resultado de SAP | ruta=%s", self._ruta_salida)
        self._sap.seleccionar_radio(SelectoresSap.RADIO_EXPORTAR_ARCHIVO)
        self._sap.clic(SelectoresSap.BOTON_CONFIRMAR)
        self._sap.llenar_campo(SelectoresSap.CAMPO_RUTA_EXPORTACION, str(self._ruta_salida.parent))
        self._sap.llenar_campo(SelectoresSap.CAMPO_NOMBRE_EXPORTACION, self._ruta_salida.name)
        self._sap.clic(SelectoresSap.BOTON_CONFIRMAR)
