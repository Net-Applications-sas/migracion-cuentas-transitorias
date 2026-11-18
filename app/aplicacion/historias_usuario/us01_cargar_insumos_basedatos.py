"""Esta historia de usuario mayormente esta encargada de realizar el cargue
de insumos hacía la base de datos, se asegura que todo este actualizado
para la ejecución del asistente ditital. En caso de no estarlo se debe reportar
a los usuarios interesados."""

import logging

import pandas as pd
from typing_extensions import override

from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.entidades.insumos import TablaInsumo
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.dominio.puertos.interfaces.us import HistoriaUsuario
from app.libreria.excepciones import ErrorCargueInsumo

logger = logging.getLogger(__name__)


class CargueInsumosDBUS01(HistoriaUsuario):
    codigo_hu = "HU01"

    def __init__(self, ctx: ContextoApp, config: ConfiguracionApp, db: PuertoBaseDatos):
        self._config, self._basedatos = config, db
        self._dbutils = UtilidadesDB(config=config, db=db)
        self._contexto = ctx

    @property
    def _mapeo_hoja_a_tabla(self) -> dict[str, str]:
        """Realiza el mapeo intermedio de los nombres de las hojas del archivo de insumos vs el
        nombre de las tablas en la base de datos. Util para evitar bottlenecks en caso de cambio de
        formato de nombramiento en hojas de insumo vs tablas.

        Retorna: diccionario con el mapeo hoja -> tabla
        """
        return {self._config.NOMBRE_HOJA_CORREOS: self._config.NOMBRE_TABLA_CORREOS}

    @override
    def ejecutar(self) -> None:
        """Realiza el cargue de insumos hacia la base de datos, se asegura que
        todo esté actualizado y registra el contexto de la historia.

        Returns:
            None: no retorna ningún valor.
        """
        mapper = self._mapeo_hoja_a_tabla
        self._actualizar_insumos_basedatos(mapper)

        if self._contexto.ctx_ejecucion is None:
            raise ValueError("No se encontró el contexto de ejecución para el ticket especificado")

        id_ticket = self._contexto.ctx_ejecucion.id_ticket
        self._dbutils.actualizar_contexto_hu(self.codigo_hu, id_ticket, {"mapeados": len(mapper)})

    def _actualizar_insumos_basedatos(self, mapeo: dict[str, str]) -> None:
        ruta = f"{self._config.RUTA_INPUT}\\{self._config.NOMBRE_INSUMO}.xlsx"
        esquema = self._config.root.base_datos.esquema

        # Iterar todas las hojas permitidas para realizar el mapeo de información
        for hoja in mapeo:
            nombre_tabla = self._mapeo_hoja_a_tabla.get(hoja)
            if nombre_tabla is None:
                logger.warning("Hoja %s no contiene mapeo a la db, se omite", hoja)
                continue

            logger.info("Procesando la hoja %s -> tabla %s", hoja, nombre_tabla)
            df = pd.read_excel(ruta, sheet_name=hoja, engine="calamine")
            tabla = TablaInsumo.desde_dataframe(hoja=nombre_tabla, df=df)

            cursor = self._basedatos.conectar()
            try:
                # Elimina todo el contenido de la tabla actual para disponer el nuevo contenido
                cursor.ejecutar(f"TRUNCATE TABLE {esquema}.{nombre_tabla}")

                if tabla.filas:
                    # Normalizar nombre de columnas cuando tienen espacios
                    cols = ", ".join(col.replace(" ", "_") for col in tabla.columnas)
                    placeholders = ", ".join("?" for _ in tabla.columnas)
                    sql = f"INSERT INTO {esquema}.{nombre_tabla} ({cols}) VALUES ({placeholders})"
                    cursor.ejecutar_muchos(consulta=sql, parametros=tabla.filas)

                # Si falla, no es recomendable haber realizado el truncate
                # Ya que se podría quedar sin información
                cursor.confirmar()
                logger.info(
                    "Hoja '%s' cargada: %d filas en '%s'", hoja, len(tabla.filas), nombre_tabla
                )
            except Exception as exc:
                cursor.revertir()
                logger.exception("Error cargando hoja '%s' en tabla '%s'", hoja, nombre_tabla)
                raise ErrorCargueInsumo(tabla=nombre_tabla, detalle=f"hoja={hoja}") from exc
            finally:
                cursor.cerrar()
