import json
import shutil
from collections.abc import Callable
from enum import IntEnum
from logging import getLogger
from pathlib import Path

import pandas as pd
from typing_extensions import override

from app.aplicacion.funciones.depurar_reporte_transitoria import DepurarReporteTransitoria
from app.aplicacion.funciones.obtener_sesion_sap import obtener_sesion_sap
from app.aplicacion.funciones.transacciones.tx00_general_se16 import TransaccionSE16
from app.aplicacion.funciones.transacciones.tx01_nit import TransaccionNIT
from app.aplicacion.funciones.transacciones.tx02_razon_social import TransaccionRazonSocial
from app.aplicacion.funciones.transacciones.tx03_denominacion_compras import (
    TransaccionDenominacionCompras,
)
from app.aplicacion.funciones.transacciones.tx04_logistico_compras import (
    TransaccionLogisticoCompras,
)
from app.aplicacion.funciones.transacciones.tx05_punto_recibo import TransaccionPuntoRecibo
from app.aplicacion.funciones.transacciones.tx06_usuario_creacion import TransaccionUsuarioCreacion
from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.entidades.transaccion import ParametrosTransaccion
from app.dominio.puertos.interfaces.us import HistoriaUsuario
from app.dominio.puertos.sap import SapInteraccionesPuerto
from app.libreria.excepciones import ErrorRpa
from app.libreria.reintentos import reintentar

logger = getLogger(__name__)


# Configuración de constantes y variables locales
class EstadoInterno(IntEnum):
    COMPLETADO = 1
    PENDIENTE = 0


# Clase principal para la generación del informe general
class GenerarInformeBaseUS03(HistoriaUsuario):
    codigo_hu = "HU03"

    def __init__(self, contexto_app: ContextoApp, informe_extemporaneo: bool = False) -> None:
        self._ctx_app, self._informe_extemporaneo = contexto_app, informe_extemporaneo
        self._config = contexto_app.configuracion
        self._db = contexto_app.basedatos
        self._esquema = contexto_app.configuracion.root.base_datos.esquema
        self._utilsdb = UtilidadesDB(self._config, self._db)

    @property
    def nombre_informe_transitoria(self) -> str:
        nombre_base = "TransitoriaConsolidadoBaseInforme"
        if self._informe_extemporaneo:
            nombre_base += "_EXTM"
        return nombre_base + "_{fecha}.xlsx"

    # Metódo publico para la generación del informe
    @override
    def ejecutar(self) -> None:
        """Activdades que se ejecutan en esta historia de usuario:

        1. Limpieza de archivo reporte descargado temporalmente
        2. Descarga de información usando las transacciones (TX) de SAP y sus diferentes tablas
        2.1 Descarga de información en sap corporativo y sap salud
        3. Alamacenamiento de la información en la base de datos
        4. Lectura de tablas para consolidar información en archivo final
        5. Aplicar nuevas reglas del informe
        5.1 Conexión con macros precreadas Aplicar nuevas reglas del informe
        6. Generación final de informe
        """
        self._id_ticket = self._obtener_id_ticket()
        contexto = self._cargar_contexto()

        sub_actividades: list[tuple[str, Callable[[dict], None]]] = [
            ("depuracion", self._depurar_reporte),
            ("descarga_informacion", self._descargar_informacion),
        ]

        try:
            for nombre, accion in sub_actividades:
                self._ejecutar_paso(contexto, nombre, accion)
        except Exception as exc:
            msg = f"Error en la ejecución actividades de HU03. {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc

    # Infraestructura interna de la historia de usuario
    def _obtener_id_ticket(self) -> int:
        ctx_ejecucion = self._ctx_app.ctx_ejecucion
        if ctx_ejecucion is None:
            raise ValueError("No se encontró el contexto de ejecución para el ticket especificado")

        return ctx_ejecucion.id_ticket

    def _cargar_contexto(self) -> dict:
        contexto = self._utilsdb.obtener_contexto_hu(self.codigo_hu, id_ticket=self._id_ticket)
        return json.loads(contexto or "{}")

    def _ejecutar_paso(self, contexto: dict, nombre: str, accion: Callable[[dict], None]) -> None:
        sub_contexto = contexto.setdefault(nombre, {"estado": EstadoInterno.PENDIENTE})
        if sub_contexto["estado"] == EstadoInterno.COMPLETADO:
            logger.info(f"Paso '{nombre}' ya completado. Se omite su ejecución.")
            return

        reintentar(self._config.CANTIDAD_INTENTOS)(accion)(sub_contexto)
        sub_contexto["estado"] = EstadoInterno.COMPLETADO
        self._utilsdb.actualizar_contexto_hu(self.codigo_hu, self._id_ticket, contexto)

    # Sub actividades de negocio
    def _depurar_reporte(self, sub_contexto: dict) -> None:
        reporte = self._obtener_reporte_transitoria()
        depurador = DepurarReporteTransitoria(reporte, self._nombre_reporte, self._config)
        ruta = depurador.depurar_reporte_transitoria()
        shutil.copy2(ruta, self._config.RUTA_OUTPUT)  # Generar una copia en output
        sub_contexto["ruta"] = str(ruta)

    def _descargar_informacion(self, sub_contexto: dict) -> None:
        # Se obtiene las sesiones de sap corporativo y sap salud para la descarga de información
        root = self._config.root
        conexiones: list[tuple[str, str]] = [
            (root.sap.conexion_corporativo, root.sap.contrasena_corporativo),
            (root.sap.conexion_salud, root.sap.contrasena_salud),
        ]

        # Truncate tables para evitar duplicidad de información en la base de datos
        transacciones_activas = json.loads(self._config.TRANSACCIONES_ACTIVAS)
        for nombre_transaccion in transacciones_activas:
            nombre_transaccion = nombre_transaccion["nombre"]
            logger.info("Truncando tabla %s.%s", self._esquema, nombre_transaccion)
            self._truncate_table(self._esquema, nombre_transaccion)

        transacciones_gestionadas: list[str] = []
        for conexion, contrasena in conexiones:
            logger.info("Gestionando transacciones para la sesión SAP para conexión: %s", conexion)
            sap = obtener_sesion_sap(self._config, conexion, contrasena)
            transacciones_gestionadas.extend(self._ejecutar_transacciones(sap))

        sub_contexto["transacciones_gestionadas"] = transacciones_gestionadas

    def _ruta_insumo(self) -> Path:
        respuesta = self._utilsdb.obtener_contexto_hu(cod_hu="HU03", id_ticket=self._id_ticket)
        contexto = json.loads(respuesta or "{}")

        if not contexto.get("depuracion") or not contexto["depuracion"].get("ruta"):
            raise ErrorRpa("Contexto de HU03 no contiene la ruta del archivo de insumo")

        return Path(contexto["depuracion"]["ruta"])

    def _ejecutar_transacciones(self, sap: SapInteraccionesPuerto) -> list[str]:
        # Implementar la lógica para ejecutar las transacciones en SAP usando el objeto `sap`
        parametros = ParametrosTransaccion(
            sap, self._config, self._db, self._id_ticket, self._ruta_insumo()
        )
        # Se listan todas las transacción que afectan a la vertical salud y corporativo
        transacciones: list[TransaccionSE16] = [
            TransaccionNIT(parametros),
            TransaccionRazonSocial(parametros),
            TransaccionDenominacionCompras(parametros),
            TransaccionLogisticoCompras(parametros),
            TransaccionPuntoRecibo(parametros),
            TransaccionUsuarioCreacion(parametros),
        ]

        transacciones_gestionadas: list[str] = []
        for transaccion in transacciones:
            logger.info("Ejecutando transacción %s", transaccion.CODIGO_TX)
            archivo = transaccion.ejecutar()
            if archivo is None:
                logger.warning("No generó archivo de la transacción %s. Se omite almacenamiento DB")
                continue
            # Realizar bulk insert en la tabla destinada para almacenar la información descargada
            self._almacenar_informacion(archivo, transaccion.CODIGO_TX)
            transacciones_gestionadas.append(transaccion.CODIGO_TX)

        return transacciones_gestionadas

    def _almacenar_informacion(self, archivo: Path, tabla: str) -> None:
        esquema = self._config.root.base_datos.esquema
        df = pd.read_csv(archivo, dtype=str)

        if df.empty:
            logger.warning("El archivo %s está vacío. Tabla %s", archivo, tabla)
            return

        df = df.astype(object).where(pd.notna(df), "-")

        columnas = list(df.columns)
        filas = list(df.itertuples(index=False, name=None))

        query = self._generar_query(esquema, columnas, tabla)
        cursor = self._db.conectar()

        try:
            cursor.ejecutar_muchos(consulta=query, parametros=filas)
            cursor.confirmar()
            logger.info("Se almacenaron %d registros en %s.%s", len(filas), esquema, tabla)
        except Exception as exc:
            cursor.revertir()
            logger.exception("Error realizando bulk insert en %s. Error=[%s]", tabla, str(exc))
            raise
        finally:
            cursor.cerrar()

    def _truncate_table(self, esquema: str, tabla: str) -> None:
        query = f"TRUNCATE TABLE {esquema}.{tabla}"
        cursor = self._db.conectar()

        try:
            cursor.ejecutar(query)
            cursor.confirmar()
            logger.info("Tabla %s.%s truncada exitosamente", esquema, tabla)
        except Exception as exc:
            cursor.revertir()
            logger.exception("Error truncando la tabla %s. Error=[%s]", tabla, str(exc))
            raise exc
        finally:
            cursor.cerrar()

    def _generar_query(self, esquema: str, columnas: list[str], tabla: str) -> str:
        nombres_columnas = ", ".join(f"[{columna}]" for columna in columnas)
        marcadores = ", ".join("?" for _ in columnas)
        return f"INSERT INTO {esquema}.{tabla} ({nombres_columnas}) VALUES ({marcadores})"

    @property
    def _nombre_reporte(self) -> str:
        fecha_reporte = self._utilsdb._consultar_fecha_programacion(id_ticket=self._id_ticket)
        return self.nombre_informe_transitoria.format(fecha=fecha_reporte.strftime("%d%m%Y"))

    # Sub-metodos que realizan actividades relacionadas a la generación del informe general
    def _obtener_reporte_transitoria(self) -> Path:
        contexto = self._utilsdb.obtener_contexto_hu(cod_hu="HU02", id_ticket=self._id_ticket)
        if contexto is None:
            raise ErrorRpa("El contexto de la HU02 no puede ser None durante ejecución de HU14")

        contexto_dict = json.loads(contexto)
        return Path(contexto_dict["descarga"]["ruta"])
