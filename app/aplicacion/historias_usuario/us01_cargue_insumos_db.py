"""Esta historia de usuario mayormente esta encargada de realizar el cargue
de insumos hacía la base de datos, se asegura que todo este actualizado
para la ejecución del asistente ditital. En caso de no estarlo se debe reportar
a los usuarios interesados.

# todo: validar las tablas que se requieren actualizar en la base de datos
# CALENDARIO CIERRE, ORG COMPRAS, CTRO LOGISTICO, GERENCIA, DIVISIONES,
# USER HIPOCONSUMO, CORREOS, ASIGNACION
# todo: actualizar las que se toman del excel de insumo (usar truncate)
# todo: actualizar las que se toman directamente desde SAP (usar truncate)
"""

import logging

import pandas as pd

from app.dominio.configuracion import Configuracion, ConfiguracionApp
from app.dominio.entidades.insumos import TablaInsumo
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario
from app.libreria.excepciones import ErrorCargueInsumo

logger = logging.getLogger(__name__)


class CargueInsumosDBUS(HistoriaUsuario):
    """docstring for CargueInsumosDBUSH."""

    # Se realiza el mapeo por el nombre de la hoja en el archivo insumo
    # Y el nombre de la tabla en la base de datos
    _MAPEO_HOJA_A_TABLA = {
        "CORREOS": "correos",
        # todo: agregar más mapeos dependiendo de las hojas de excel y las tablas
    }
    codigo_hu = "HU01"

    def __init__(
        self, config: ConfiguracionApp, config_raiz: Configuracion, db: PuertoBaseDatos
    ):
        self._config = config
        self._config_raiz = config_raiz
        self._base_datos = db

    def ejecutar(self) -> None:
        self._actualizar_insumos_basedatos()

    def _actualizar_insumos_basedatos(self) -> None:
        ruta = f"{self._config.RUTA_INPUT}\\{self._config.NOMBRE_INSUMO}.xlsx"
        esquema = self._config_raiz.base_datos.esquema

        # Iterar todas las hojas permitidas para realizar el mapeo de información
        for hoja in self._MAPEO_HOJA_A_TABLA:
            nombre_tabla = self._MAPEO_HOJA_A_TABLA.get(hoja)
            if nombre_tabla is None:
                logger.warning("Hoja %s no contiene mapeo a la db, se omite", hoja)
                continue

            logger.info("Procesando la hoja %s -> tabla %s", hoja, nombre_tabla)
            df = pd.read_excel(ruta, sheet_name=hoja)
            tabla = TablaInsumo.desde_dataframe(hoja=nombre_tabla, df=df)

            cursor = self._base_datos.conectar()
            try:
                cursor.ejecutar(f"TRUNCATE TABLE {esquema}.{nombre_tabla}")
                if tabla.filas:
                    cols = ", ".join(tabla.columnas)
                    placeholders = ", ".join("?" for _ in tabla.columnas)
                    sql = f"""INSERT INTO {esquema}.{nombre_tabla} ({cols}) 
                    VALUES ({placeholders})"""
                    cursor.ejecutar_muchos(consulta=sql, parametros=tabla.filas)
                # Si falla, no es recomendable haber realizado el truncate
                # Ya que se podría quedar sin información
                cursor.confirmar()
                logger.info(
                    "Hoja '%s' cargada: %d filas en '%s'",
                    hoja,
                    len(tabla.filas),
                    nombre_tabla,
                )
            except Exception as exc:
                cursor.revertir()
                logger.exception(
                    "Error cargando hoja '%s' en tabla '%s'", hoja, nombre_tabla
                )
                raise ErrorCargueInsumo(tabla=nombre_tabla, detalle=f"hoja={hoja}") from exc
            finally:
                cursor.cerrar()
