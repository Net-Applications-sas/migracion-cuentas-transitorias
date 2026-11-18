from enum import StrEnum
from logging import getLogger
from pathlib import Path
from typing import assert_never

import pandas as pd

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.creacion_archivo_base import LookupDB, LookupHoja, LookupPersonalizado
from app.dominio.puertos.base_datos import CursorBaseDatos, PuertoBaseDatos
from app.libreria.excepciones import ErrorFlujoTrabajo

logger = getLogger(__name__)


class Columnas(StrEnum):
    DOC_COMPRAS = "Doc.compr."
    NIT = "nit"
    RAZON_SOCIAL = "razon_social"
    DENOMINACION_COMPRAS = "denominacion_compras"
    LOG_COMPRAS = "logistico_compras"
    PUNTO_RECIBO = "punto_recibo"
    USUARIO_CREACION = "usuario_creacion"
    PROPIAS_TRANSVERSALES = "prop_multi"
    ORGANIZACION_COMPRAS = "org_compras"
    NOMBRE_NEGOCIO = "nombre_negocio"
    UNIDAD_DETALLADA = "unidad_detallada"
    SUB_DIVISION = "sub_division"
    CEBE = "CeBe"


Paso = LookupDB | LookupHoja | LookupPersonalizado


class InsertarDatosEnColumnas:
    def __init__(self, config: ConfiguracionApp, db: PuertoBaseDatos, esquema: str) -> None:
        self._config = config
        self._db = db
        self._esquema = esquema
        self._informe: Path = Path(self._config.RUTA_INPUT) / f"{self._config.NOMBRE_INSUMO}.xlsx"

        # Configuración de información para insertar en le archivo informe base
        self._pasos: tuple[Paso, ...] = (
            LookupDB(
                origen=Columnas.DOC_COMPRAS,
                destino=Columnas.NIT,
                tabla="nit",
                clave="documento_compras",
                valor="nit",
            ),
            LookupDB(
                origen=Columnas.NIT,
                destino=Columnas.RAZON_SOCIAL,
                tabla="razon_social",
                clave="nit",
                valor="razon_social",
            ),
            LookupDB(
                origen=Columnas.DOC_COMPRAS,
                destino=Columnas.ORGANIZACION_COMPRAS,
                tabla="nit",
                clave="documento_compras",
                valor="organizacion_compras",
            ),
            LookupDB(
                origen=Columnas.ORGANIZACION_COMPRAS,
                destino=Columnas.DENOMINACION_COMPRAS,
                tabla="denominacion_compras",
                clave="organizacion_compras",
                valor="denominacion_compras",
            ),
            LookupDB(
                origen=Columnas.DOC_COMPRAS,
                destino=Columnas.LOG_COMPRAS,
                tabla="logistico_compras",
                clave="documento_compras",
                valor="logistico_compras",
            ),
            LookupDB(
                origen=Columnas.LOG_COMPRAS,
                destino=Columnas.PUNTO_RECIBO,
                tabla="punto_recibo",
                clave="logistico_compras",
                valor="punto_recibo",
            ),
            LookupHoja(
                origen=Columnas.ORGANIZACION_COMPRAS,
                destino=Columnas.PROPIAS_TRANSVERSALES,
                nombre_hoja=config.NOMBRE_HOJA_PROPMULT,
                clave="organizacion_compras",
                valor="prop_mult",
            ),
            LookupPersonalizado(  # Este paso tiene una lógica de cálculo personalizada
                origen=Columnas.CEBE,
                destino=Columnas.UNIDAD_DETALLADA,
                nombre_hoja=config.NOMBRE_HOJA_UNIDAD_DETALLADA,
                clave="CeBe",
                valor="unidad_detallada",
                calcular=self._calcular_unidad_detallada,
            ),
            LookupHoja(
                origen=Columnas.UNIDAD_DETALLADA,
                destino=Columnas.SUB_DIVISION,
                nombre_hoja=config.NOMBRE_HOJA_SUBDIVISION,
                clave="unidad_detallada",
                valor="sub_division",
            ),
            LookupHoja(
                origen=Columnas.UNIDAD_DETALLADA,
                destino=Columnas.NOMBRE_NEGOCIO,
                nombre_hoja=config.NOMBRE_HOJA_SUBDIVISION,
                clave="unidad_detallada",
                valor="nombre_negocio",
            ),
            LookupDB(
                origen=Columnas.DOC_COMPRAS,
                destino=Columnas.USUARIO_CREACION,
                tabla="usuario_creacion",
                clave="documento_compras",
                valor="usuario_creacion",
            ),
        )

    def ejecutar(self, df: pd.DataFrame) -> pd.DataFrame:
        """Ejecuta la secuencia de lookups configurada: para cada paso, calcula
        los valores de la columna destino y completa solo las celdas vacías.

        Args:
            df (pd.DataFrame): DataFrame del informe base con las columnas
                origen y destino de cada lookup.

        Returns:
            pd.DataFrame: DataFrame con las columnas destino completadas
            según la configuración de lookups.
        """
        for paso in self._pasos:
            logger.info(f"Insertando información del paso: {paso.destino}")
            valores = (
                df[paso.origen]
                .map(lambda x: self._normalizar(x) if pd.notna(x) else x)
                .map(self._lookup(paso, df))
            )
            mask = df[paso.destino].isna() | df[paso.destino].astype(str).eq("")
            df.loc[mask, paso.destino] = valores.loc[mask]
        return df

    def _lookup(self, paso: Paso, df: pd.DataFrame) -> dict[str, object]:
        match paso:
            case LookupPersonalizado():  # Punto clave para escalar las necesidades del flujo
                return paso.calcular(df, paso)  # Retorna un diccionario para mapear
            case LookupDB():
                claves = df[paso.origen].dropna().astype(str).str.strip().unique().tolist()
                self._poblar_tabla_temporal(claves)
                return self._consultar_db(paso)
            case LookupHoja():
                hoja = self._leer_hoja(paso.nombre_hoja)
                claves = hoja[paso.clave].astype("string").str.strip().str.casefold()
                return dict(zip(claves, hoja[paso.valor], strict=True))
            case _:
                assert_never(paso)  # Para asegurar que todos los casos están cubiertos

    @staticmethod
    def _normalizar(valor: object) -> str:
        return str(valor).strip().casefold()

    def _leer_hoja(self, nombre_hoja: str) -> pd.DataFrame:
        return pd.read_excel(self._informe, sheet_name=nombre_hoja, engine="calamine")

    def _consultar_db(self, paso: LookupDB) -> dict[str, object]:
        consulta = f"""
            SELECT {paso.clave}, {paso.valor}
            FROM {self._esquema}.{paso.tabla}
            WHERE {paso.clave} IN (SELECT ta.argumento FROM {self._esquema}.tmp_argumentos ta)
        """
        resultado = self._db.seleccionar(consulta=consulta)
        return {self._normalizar(fila[0]): fila[1] for fila in resultado or []}

    def _poblar_tabla_temporal(self, claves: list[str]) -> None:
        if not claves:
            logger.warning("No se proporcionaron claves para poblar la tabla temporal")
            raise ValueError("No se proporcionaron claves para poblar la tabla temporal")

        consulta = f"INSERT INTO {self._esquema}.tmp_argumentos (argumento) VALUES (?)"
        cursor = self._db.conectar()

        try:
            self._truncar_tabla_temporal(cursor)
            cursor.ejecutar_muchos(consulta=consulta, parametros=[(clave,) for clave in claves])
            cursor.confirmar()
        except Exception as exc:
            cursor.revertir()
            logger.error("Error poblando la tabla temporal: %s", exc)
            raise
        finally:
            cursor.cerrar()

    def _truncar_tabla_temporal(self, cursor: CursorBaseDatos) -> None:
        try:
            cursor.ejecutar(consulta=f"TRUNCATE TABLE {self._esquema}.tmp_argumentos")
            cursor.confirmar()
        except Exception as exc:
            cursor.revertir()
            logger.error("Error truncando la tabla temporal: %s", exc)
            raise

    def _calcular_unidad_detallada(
        self, df: pd.DataFrame, paso: LookupPersonalizado
    ) -> dict[str, object]:
        reglas_df = self._leer_hoja(nombre_hoja="busqueda-negocios")
        reglas = {regla[0]: regla[1] for regla in reglas_df.itertuples(index=False)}
        hoja = self._leer_hoja(paso.nombre_hoja)

        hoja_idx = (
            hoja.assign(cebe=hoja["cebe"].astype(str))
            .drop_duplicates(subset=["cebe"], keep="first")
            .set_index("cebe")
        )

        resultado: dict[str, object] = {}
        for division, columna in reglas.items():
            if columna not in hoja.columns:
                # Columna se comporta como json cuando ingresa a esta condición
                match division:
                    case "COMD":  # Regla especial para COMD
                        self._regla_comd(division, df, columna)
                        continue
                    case _:
                        # Una división sin columna asociada en la hoja es un error
                        # de configuración del insumo, no un caso imposible de tipos.
                        raise ErrorFlujoTrabajo(
                            f"La división '{division}' no tiene la columna '{columna}' en la "
                            f"hoja '{paso.nombre_hoja}'. Revise la hoja de reglas "
                            f"'busqueda-negocios' del insumo."
                        )

            df_tmp = df[df["Div."] == division].drop_duplicates(subset=["CeBe"], keep="first")
            cebes = df_tmp["CeBe"].astype(str)

            existe = cebes.isin(hoja_idx.index)
            valores = cebes.map(hoja_idx[columna]).where(existe, "-")
            if not existe.all():
                logger.warning(
                    "No se encontraron valores para la columna '%s'. Hoja '%s'. División '%s': %s",
                    columna,
                    paso.nombre_hoja,
                    division,
                    cebes[~existe].tolist(),
                )
            claves = df_tmp[paso.clave].map(self._normalizar)  # Normalizar para relizar el cruce
            resultado.update(zip(claves, valores, strict=True))

        return resultado

    def _regla_comd(self, division: str, df: pd.DataFrame, contexto: str) -> None:
        import json  # Simula un lazy import, solo importa cuando sea necesario para esta función

        reg = json.loads(contexto)  # Diccionario para validación de reglas
        # Solo aplica la regla para la división COMD
        mask = df["Div."].fillna("").astype(str).str.strip().eq(division.strip())
        origen = df.loc[mask, reg["origen"]].astype(str).str.strip()
        df.loc[mask, reg["destino"]] = origen.str.startswith(reg["prefijo"], na=False).map(
            {True: reg["categoria"], False: reg["default"]}
        )
