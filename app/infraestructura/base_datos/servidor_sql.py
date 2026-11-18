import logging

import pyodbc

from app.dominio.entidades.base_datos import ModeloBaseDatos
from app.dominio.puertos.base_datos import PuertoBaseDatos

logger = logging.getLogger(__name__)


class _CursorAdaptador:
    """Wrappeador de pyodbc.Cursor para cumplir el protocolo CursorBaseDatos."""

    def __init__(self, cursor: pyodbc.Cursor):
        self._cursor = cursor

    def ejecutar(self, consulta: str, parametros: tuple | None = None) -> None:
        """Ejecuta una consulta SQL en el cursor.

        Args:
            consulta (str): sentencia SQL a ejecutar.
            parametros (tuple | None): parámetros de la consulta; None si no
                tiene (por defecto None).

        Returns:
            None: no retorna ningún valor.
        """
        self._cursor.execute(consulta, parametros or ())

    def obtener_todas(self) -> list[tuple]:
        """Obtiene todas las filas resultantes de la última consulta ejecutada.

        Returns:
            list[tuple]: filas resultantes convertidas a tuplas.
        """
        return [tuple(row) for row in self._cursor.fetchall()]  # type: ignore

    def cerrar(self) -> None:
        """Cierra el cursor y libera sus recursos.

        Returns:
            None: no retorna ningún valor.
        """
        self._cursor.close()

    def ejecutar_muchos(self, consulta: str, parametros: list[tuple]) -> None:
        """Ejecuta una misma consulta con un lote de parámetros en una sola
        ida al servidor (fast_executemany).

        Args:
            consulta (str): sentencia SQL a ejecutar para cada lote de parámetros.
            parametros (list[tuple]): lista de tuplas de parámetros del lote.

        Returns:
            None: no retorna ningún valor.
        """
        # fast_executemany serializa el lote completo en una sola ida al servidor
        # (por defecto pyodbc envía una ida y vuelta por fila). Se activa solo
        # durante esta operación para no alterar el comportamiento de execute().
        self._cursor.fast_executemany = True
        try:
            self._cursor.executemany(consulta, parametros)
        finally:
            self._cursor.fast_executemany = False

    def confirmar(self) -> None:
        """Confirma (commit) la transacción actual del cursor.

        Returns:
            None: no retorna ningún valor.
        """
        self._cursor.commit()

    def revertir(self) -> None:
        """Revierte (rollback) la transacción actual del cursor.

        Returns:
            None: no retorna ningún valor.
        """
        self._cursor.rollback()

    def obtener_una(self) -> tuple | None:
        """Obtiene la primera fila resultante de la última consulta ejecutada.

        Returns:
            tuple | None: primera fila resultante, o None si la consulta no
            produjo filas.
        """
        # fetchone() puede retornar None cuando la consulta no produce filas:
        # en ese caso se retorna None y no un TypeError.
        fila = self._cursor.fetchone()
        if fila is None:
            return None

        return fila[0]


class ServidorSQL(PuertoBaseDatos):
    """Implementación de PuertoBaseDatos sobre pyodbc.

    Mantiene una única conexión reutilizada durante toda la corrida: se abre
    de forma perezosa en la primera consulta, se reabre si el servidor la
    cerró (timeout por inactividad) y se cierra de forma explícita mediante
    `cerrar()` al finalizar la aplicación. Evita abrir una conexión TCP por
    cada consulta y las conexiones huérfanas que quedaban a meros del GC.
    """

    def __init__(self, config_bd: ModeloBaseDatos) -> None:
        self._confiar_certificado = config_bd.servidor_confiar_certificado
        self.cadena_conexion = (
            "DRIVER={ODBC Driver 17 for SQL Server};"
            f"SERVER={config_bd.ip};"
            f"Database={config_bd.base_datos};"
            f"UID={config_bd.usuario};"
            f"PWD={config_bd.contrasena};"
            f"TrustServerCertificate={'yes' if self._confiar_certificado else 'no'};"
        )
        self._conexion: pyodbc.Connection | None = None

    def _obtener_conexion(self) -> pyodbc.Connection:
        if self._conexion is None or self._conexion.closed:
            try:
                self._conexion = pyodbc.connect(self.cadena_conexion)
                logger.info("Conexión a SQL Server establecida correctamente")
            except Exception as e:
                logger.exception("Error al conectar a la base de datos")
                self._conexion = None
                raise ConnectionError(f"Error al conectar a la base de datos: {e}") from e
        return self._conexion

    def conectar(self) -> _CursorAdaptador:
        """Obtiene un cursor de base de datos, abriendo la conexión si es necesario.

        Returns:
            _CursorAdaptador: cursor adaptado al protocolo CursorBaseDatos.
        """
        return _CursorAdaptador(self._obtener_conexion().cursor())

    def seleccionar(self, consulta: str, parametros: tuple | None = None) -> list[tuple] | None:
        """Ejecuta una consulta de selección y retorna las filas resultantes.

        Args:
            consulta (str): sentencia SQL SELECT a ejecutar.
            parametros (tuple | None): parámetros de la consulta; None si no
                tiene (por defecto None).

        Returns:
            list[tuple] | None: filas resultantes convertidas a tuplas.
        """
        logger.debug("Ejecutando consulta SQL: %s", consulta)
        cursor = self.conectar()
        try:
            cursor.ejecutar(consulta=consulta, parametros=parametros)
            filas = cursor.obtener_todas()
            # Confirma y libera los locks de la lectura de inmediato; sin esto
            # la transacción de la consulta queda abierta hasta el próximo commit.
            cursor.confirmar()
            return filas
        finally:
            cursor.cerrar()

    def cerrar(self) -> None:
        """Cierra la conexión a SQL Server mantenida por el adaptador.

        Returns:
            None: no retorna ningún valor.
        """
        if self._conexion is not None and not self._conexion.closed:
            self._conexion.close()
            logger.info("Conexión a SQL Server cerrada correctamente")
        self._conexion = None
