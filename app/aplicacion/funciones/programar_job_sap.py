from datetime import datetime
from logging import getLogger

from app.dominio.entidades.sap import ProgramadorJobSap
from app.libreria.excepciones import ErrorRpa

logger = getLogger(__name__)


class ProgramarJobSap:
    def __init__(self, programador: ProgramadorJobSap) -> None:
        self._config = programador.configuracion
        self._esquema = programador.configuracion.root.base_datos.esquema
        self._id_ticket = programador.id_ticket
        self._db = programador.db
        self._sap = programador.sap

    def programar_job_sap(self):
        """Programa el job dentro del aplicativo de sap para descargar el reporte de transitoria
        1. Obtener fecha para programar el reporte
        2. Diligenciar campos en formulario sap
        3. Programar reporte usando fecha y hora"""
        fecha_reporte = self._obtener_fecha_reporte()  # En formato dd.mm.yyy
        self._diligenciar_formulario_sap(fecha=fecha_reporte)

    def _diligenciar_formulario_sap(self, fecha: str) -> None:
        # todo: mejorar el diligenciamiento de los campos para la programación del reporte
        self._sap.iniciar_transaccion(self._config.TRANSACCION_REPORTE)
        self._sap.llenar_campo("wnd[0]/usr/ctxtSD_SAKNR-LOW", self._config.CUENTA_MAYOR)

        self._sap.llenar_campo("wnd[0]/usr/ctxtPA_STIDA", "08.12.2026")  # formato: dd.mm.yyyy
        self._sap.llenar_campo("wnd[0]/usr/ctxtPA_VARI", "/JUDITH")
        self._sap.llenar_campo("wnd[0]/usr/ctxtSD_BUKRS-LOW", "COL1")

        self._sap.clic("wnd[0]/tbar[1]/btn[28]")
        self._sap.simular_key(9)  # todo: revisar
        self._sap.simular_key(13)  # todo: revisar
        self._sap.clic("wnd[1]/usr/btnDATE_PUSH")

    def _obtener_fecha_reporte(self) -> str:
        query = f"SELECT fecha_reporte FROM {self._esquema}.ticket_insumo WHERE id_ticket = ?"

        try:
            resultado = self._db.seleccionar(consulta=query, parametros=(self._id_ticket,))
            if not resultado:
                raise ValueError("No se encontró la fecha del reporte para el ticket especificado")

            resultado = resultado[0][0]
            assert isinstance(resultado, datetime)
            return resultado.strftime("%d.%m.%Y")
        except Exception as exc:
            msg = "Error obteniendo la fecha del reporte para programar el job"
            logger.exception(msg)
            raise ErrorRpa(f"{msg}: {exc}") from exc
