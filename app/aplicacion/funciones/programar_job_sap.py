from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import IntEnum
from logging import getLogger

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.sap import CampoSap
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.dominio.puertos.sap import SapInteraccionesPuerto
from app.libreria.excepciones import ErrorConexionSap, ErrorRpa
from app.libreria.reintentos import reintentar

logger = getLogger(__name__)


# Configuración de constantes
class VKey(IntEnum):
    IMPRESION_FONDO = 9  # Simula F9
    ENTER = 13  # Simula Shift+F1
    INICIAR_SEGUNDO_PLANO = 11  # Simula F11
    SALIR_TRANSACCION = 3  # Simula F3
    ACTIVAR_VISTA_ENTRADA = 28  # Simula F4


# Configuración de selectores
class SelectoresSap:
    CUENTA_MAYOR = "wnd[0]/usr/ctxtSD_SAKNR-LOW"
    FECHA_REPORTE = "wnd[0]/usr/ctxtPA_STIDA"
    LAYOUT_TRANSITORIA = "wnd[0]/usr/ctxtPA_VARI"
    CUENTA_TRANSITORIA = "wnd[0]/usr/ctxtSD_BUKRS-LOW"
    FECHA_PROGRAMACION = "wnd[1]/usr/ctxtBTCH1010-SDLSTRTDT"
    HORA_PROGRAMACION = "wnd[1]/usr/ctxtBTCH1010-SDLSTRTTM"
    DETALLES_JOB = "wnd[0]/tbar[1]/btn[28]"
    CAMPO_FECHA = "wnd[1]/usr/btnDATE_PUSH"
    BOTON_INICIAR = "wnd[1]/tbar[0]/btn[0]"


@dataclass
class ConfigProgramadorJob:
    configuracion: ConfiguracionApp
    id_ticket: int
    db: PuertoBaseDatos
    sap: SapInteraccionesPuerto


# Lógica para la programación del job
class ProgramadorJobSap:
    FORMATO_FECHA_SAP = "%d.%m.%Y"
    FORMATO_HORA_SAP = "%H:%M:%S"
    MENSAJE_JOB_CREADO = "job creada"

    def __init__(self, programador: ConfigProgramadorJob) -> None:
        self._config = programador.configuracion
        self._esquema = programador.configuracion.root.base_datos.esquema
        self._id_ticket = programador.id_ticket
        self._db = programador.db
        self._sap = programador.sap

    # Lógica de actividades principales
    def programar_job_sap(self) -> None:
        """Programa el job dentro del aplicativo de SAP para descargar el
        reporte de transitoria.

        Args:
            None: no recibe argumentos (usa la configuración y el ticket con
                los que se construyó el programador).

        Returns:
            None: no retorna ningún valor.
        """
        fecha_reporte = self._obtener_fecha_reporte()  # En formato dd.mm.yyy
        self._diligenciar_formulario_sap(fecha=fecha_reporte)
        self._programar_reporte()

    # Sub-funciones para generación de job
    def _diligenciar_formulario_sap(self, fecha: str) -> None:
        campos_sap: list[CampoSap] = [
            CampoSap(path=SelectoresSap.CUENTA_MAYOR, valor=self._config.CUENTA_MAYOR),
            CampoSap(path=SelectoresSap.FECHA_REPORTE, valor=fecha),
            CampoSap(path=SelectoresSap.LAYOUT_TRANSITORIA, valor=self._config.LAYOUT_TRANSITORIA),
            CampoSap(path=SelectoresSap.CUENTA_TRANSITORIA, valor=self._config.CUENTA_TRANSITORIA),
        ]
        self._sap.iniciar_transaccion(self._config.TRANSACCION_REPORTE)
        self._sap.simular_key(VKey.ACTIVAR_VISTA_ENTRADA)  # Necesario para mitigar CeBes vacios
        for campo in campos_sap:
            self._sap.llenar_campo(campo.path, campo.valor)

    @reintentar()
    def _programar_reporte(self) -> None:
        logger.info("Iniciando la programación del reporte en sap")
        try:
            self._digitar_detalles_job()
            self._diligenciar_campos_programacion()
            self._iniciar_segundo_plano()

            mensaje = self._sap.obtener_texto_barra_estado()
            logger.info("Mensaje de estado inicio generación reporte: %s", mensaje)
            if self.MENSAJE_JOB_CREADO not in mensaje.lower():
                raise ErrorConexionSap("No se pudo programar el job en SAP")

            self._cerrar_transaccion()
        except Exception as exc:
            msg = "Error programando el reporte en sap"
            logger.exception(msg)
            raise ErrorRpa(f"{msg}: {exc}") from exc

    def _cerrar_transaccion(self) -> None:
        self._sap.simular_key(VKey.SALIR_TRANSACCION)

    def _digitar_detalles_job(self) -> None:
        self._sap.clic(SelectoresSap.DETALLES_JOB)
        self._sap.simular_key(VKey.IMPRESION_FONDO)
        self._sap.simular_key(VKey.ENTER)
        self._sap.clic(SelectoresSap.CAMPO_FECHA)

    def _iniciar_segundo_plano(self) -> None:
        self._sap.clic(SelectoresSap.BOTON_INICIAR)
        self._sap.simular_key(VKey.INICIAR_SEGUNDO_PLANO)

    def _diligenciar_campos_programacion(self) -> None:
        fecha_programacion = self._calcular_marca_programacion()
        self._guardar_marca_programacion(fecha_programacion)
        fecha = fecha_programacion.strftime(self.FORMATO_FECHA_SAP)
        hora = fecha_programacion.strftime(self.FORMATO_HORA_SAP)

        campos_programacion: list[CampoSap] = [
            CampoSap(path=SelectoresSap.FECHA_PROGRAMACION, valor=fecha),
            CampoSap(path=SelectoresSap.HORA_PROGRAMACION, valor=hora),
        ]
        # Diligenciar campos para la programación del reporte
        for campo in campos_programacion:
            self._sap.llenar_campo(campo.path, campo.valor)

    def _calcular_marca_programacion(self) -> datetime:
        return datetime.now() + timedelta(minutes=self._config.TIEMPO_PROGRAMACION)

    def _guardar_marca_programacion(self, marca: datetime) -> None:
        query = f"""
        UPDATE {self._esquema}.ticket_insumo
        SET
        marca_programacion = ?
        WHERE id_ticket = ?
        """
        cursor = self._db.conectar()

        try:
            cursor.ejecutar(query, (marca, self._id_ticket))
            cursor.confirmar()
        except Exception as exc:
            msg = "Error guardando la marca de programación en la base de datos"
            logger.exception("%s %s", msg, str(exc))
            raise ErrorRpa(f"{msg}: {exc}") from exc
        finally:
            cursor.cerrar()

    def _obtener_fecha_reporte(self) -> str:
        query = f"SELECT fecha_reporte FROM {self._esquema}.ticket_insumo WHERE id_ticket = ?"

        try:
            resultado = self._db.seleccionar(consulta=query, parametros=(self._id_ticket,))
            if not resultado:
                raise ValueError("No se encontró la fecha del reporte para el ticket especificado")

            resultado = resultado[0][0]
            if not isinstance(resultado, datetime):
                raise TypeError(f"Se esperaba datetime, se recibió {type(resultado)}")
            return resultado.strftime(self.FORMATO_FECHA_SAP)
        except Exception as exc:
            msg = "Error obteniendo la fecha del reporte para programar el job"
            logger.exception(msg)
            raise ErrorRpa(f"{msg}: {exc}") from exc
