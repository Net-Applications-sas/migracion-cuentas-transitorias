import logging
from enum import IntEnum, StrEnum
from pathlib import Path

from typing_extensions import override

from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.transaccion import MesajesErrorSap, ParametrosTransaccion
from app.dominio.puertos.interfaces.transaccion import Transaccion
from app.libreria.excepciones import ErrorRpa
from app.libreria.utils import leer_archivo_excel, normalizar_datatx

logger = logging.getLogger(__name__)


class VKey(IntEnum):
    CERRAR = 15


class SelectoresSap(StrEnum): ...


class TransaccionRazonSocial(Transaccion):
    TRANSACCION_TABLA = ""
    COLUMNAS_INSUMO: list[str] = []
    COLUMNAS_SAP: dict[str, str] = {}

    def __init__(self, parametros: ParametrosTransaccion) -> None:
        self._sap = parametros.sap
        self._config = parametros.config
        self._utils_db = UtilidadesDB(self._config, parametros.db)
        self._id_ticket = parametros.id_ticket
        self._ruta_insumo = parametros.ruta_insumo

        # Validar previamente el archivo de salida
        if self._ruta_salida.exists():
            logger.info("Archivo salida existe, será sobrescrito | archivo=%s", self._ruta_salida)
            self._ruta_salida.unlink()

    @override
    def ejecutar(self) -> Path:
        logger.info("Iniciando transacción NIT | transacción=%s", self._config.TRANSACCION_SE)
        logger.debug("Leyendo documentos de compra desde %s", self._ruta_insumo)

        data = leer_archivo_excel(
            ruta=str(self._ruta_insumo),
            hoja=self._config.NOMBRE_HOJA_REPORTE_LIMPIO,
            columnas=self.COLUMNAS_INSUMO,
        )
        data.to_clipboard(index=False, header=False)
        self._ejecutar_consulta()
        self._exportar_resultado()

        normalizar_datatx(str(self._ruta_salida), list(self.COLUMNAS_SAP.keys()), self.COLUMNAS_SAP)

        logger.info("Transacción NIT finalizada | archivo=%s", self._ruta_salida)
        return self._ruta_salida

    @override
    def finalizar(self) -> None:
        logger.info("Finalizando transacción Razón Social")
        self._sap.simular_key(VKey.CERRAR)

    @property
    def _ruta_salida(self) -> Path:
        ruta_temporal = Path(self._config.FOLDER_LOCAL) / Path(self._config.RUTA_TEMPORALES)
        return ruta_temporal / f"{self._config.NOMBRE_TMP_TX}.csv"

    def _ejecutar_consulta(self) -> None:
        logger.debug("Ejecutando consulta de tabla %s en SAP", self.TRANSACCION_TABLA)
        self._sap.iniciar_transaccion(self._config.TRANSACCION_SE)

        if MesajesErrorSap.FALTA_AUTORIZACION in self._sap.obtener_texto_barra_estado().lower():
            logger.error("Falta autorización para ejecutar la transacción SE16N")
            raise ErrorRpa("Usuario no tiene autorización para ejecutar la transacción SE16N")

        # todo: implementar la lógica de llenado de campos y ejecución de la transacción en SAP para la tabla correspondiente a Razón Social

    def _exportar_resultado(self) -> None:
        # todo: implementar la lógica de exportación del resultado de SAP a un archivo CSV
        raise NotImplementedError("Implementar la exportación del resultado SAP")
