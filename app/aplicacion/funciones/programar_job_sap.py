from dataclasses import dataclass
from datetime import datetime, timedelta
from logging import getLogger

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.sap import CampoSap
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.infraestructura.erp.sap_gui import SapInteraccionesAdaptador
from app.libreria.excepciones import ErrorConexionSap, ErrorRpa
from app.libreria.reintentos import reintentar

logger = getLogger(__name__)


# Usar patrón composition para las inyección de parametros
@dataclass
class ProgramadorJobSap:
    configuracion: ConfiguracionApp
    id_ticket: int
    db: PuertoBaseDatos
    sap: SapInteraccionesAdaptador


class SapKeyTransitoria:
    IMPRESION_FONDO = 9  # Simula F9
    ENTER = 13  # Simula Shift+F1
    INICIAR_SEGUNDO_PLANO = 11  # Simula F11
    SALIR_TRANSACCION = 3  # Simula F3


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
        self._programar_reporte()

    def _diligenciar_formulario_sap(self, fecha: str) -> None:
        campos_sap: list[CampoSap] = [
            CampoSap(path="wnd[0]/usr/ctxtSD_SAKNR-LOW", valor=self._config.CUENTA_MAYOR),
            CampoSap(path="wnd[0]/usr/ctxtPA_STIDA", valor=fecha),
            CampoSap(path="wnd[0]/usr/ctxtPA_VARI", valor=self._config.LAYOUT_TRANSITORIA),
            CampoSap(path="wnd[0]/usr/ctxtSD_BUKRS-LOW", valor=self._config.CUENTA_TRANSITORIA),
        ]
        self._sap.iniciar_transaccion(self._config.TRANSACCION_REPORTE)
        for campo in campos_sap:
            self._sap.llenar_campo(campo.path, campo.valor)

    @reintentar()
    def _programar_reporte(self) -> None:
        fecha_programacion = self._obtener_marca_programacion()
        fecha = fecha_programacion.strftime("%d.%m.%Y")
        hora = fecha_programacion.strftime("%H:%M:%S")
        campos_programacion: list[CampoSap] = [
            CampoSap(path="wnd[1]/usr/ctxtBTCH1010-SDLSTRTDT", valor=fecha),
            CampoSap(path="wnd[1]/usr/ctxtBTCH1010-SDLSTRTTM", valor=hora),
        ]
        try:
            self._sap.clic("wnd[0]/tbar[1]/btn[28]")
            self._sap.simular_key(SapKeyTransitoria.IMPRESION_FONDO)
            self._sap.simular_key(SapKeyTransitoria.ENTER)
            self._sap.clic("wnd[1]/usr/btnDATE_PUSH")
            # Diligenciar campos para la programación del reporte
            for campo in campos_programacion:
                self._sap.llenar_campo(campo.path, campo.valor)

            self._sap.clic("/app/con[0]/ses[0]/wnd[1]/tbar[0]/btn[0]")
            self._sap.simular_key(SapKeyTransitoria.INICIAR_SEGUNDO_PLANO)

            mensaje = self._sap.obtener_texto_barra_estado()
            logger.info("Mensaje de estado inicio generación reporte: %s", mensaje)
            if "job creada" not in mensaje:
                raise ErrorConexionSap("No se pudo programar el job en SAP")

            self._sap.simular_key(SapKeyTransitoria.SALIR_TRANSACCION)
        except Exception as exc:
            msg = "Error programando el reporte en sap"
            logger.exception(msg)
            raise ErrorRpa(f"{msg}: {exc}") from exc

    def _obtener_marca_programacion(self) -> datetime:
        marca = datetime.now() + timedelta(minutes=5)
        query = f"""
        UPDATE {self._esquema}.ticket_insumo 
        SET marca_programacion = ? WHERE id_ticket = ?
        """

        try:
            cursor = self._db.conectar()
            cursor.ejecutar(query, (marca, self._id_ticket))
            cursor.confirmar()
            return marca
        except Exception as exc:
            msg = "Error obteniendo la marca de programación"
            logger.exception("%s %s", msg, str(exc))
            raise ErrorRpa(f"{msg}: {exc}") from exc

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
