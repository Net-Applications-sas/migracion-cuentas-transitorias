import json
from enum import StrEnum
from logging import getLogger
from pathlib import Path

import pandas as pd
from typing_extensions import override

from app.aplicacion.funciones.insertar_informacion import InsertarDatosEnColumnas
from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.contexto import ContextoApp
from app.dominio.puertos.interfaces.us import HistoriaUsuario
from app.libreria.excepciones import ErrorRpa
from app.libreria.utils import leer_archivo_excel

logger = getLogger(__name__)


class ColFechas(StrEnum):
    FECHA_CONTABILIDAD = "Fe.contab."
    FECHA_VALOR = "Fecha valor"


class ConsolidarReporteBaseUS04(HistoriaUsuario):
    codigo_hu = "HU04"

    def __init__(self, contexto_app: ContextoApp, informe_extemporaneo: bool = False) -> None:
        self._contexto_app, self._informe_extemporaneo = contexto_app, informe_extemporaneo
        self._config = contexto_app.configuracion
        self._db = contexto_app.basedatos
        self._esquema = contexto_app.configuracion.root.base_datos.esquema
        self._utilsdb = UtilidadesDB(self._config, self._db)

    @override
    def ejecutar(self) -> None:
        """Consolida el reporte base: inserta las columnas adicionales, realiza
        los lookups contra la base de datos y las hojas del insumo, normaliza
        nombres, tipos numéricos y fechas, y genera el informe final en Excel.

        Returns:
            None: no retorna ningún valor.

        Raises:
            ErrorRpa: si no hay contexto previo de la HU03, falta alguna
                columna de fecha o falla la consolidación.
        """
        self._id_ticket = self._obtener_id_ticket()
        self._contexto_previo = self._obtener_contexto_previo()
        if not self._contexto_previo:
            logger.warning("No se encontró contexto previo para la HU03")
            raise ErrorRpa("No se encontro contexto previo para la HU03")

        df = leer_archivo_excel(str(self.ruta_reporte), self._config.NOMBRE_HOJA_REPORTE_LIMPIO)
        assert isinstance(df, pd.DataFrame)  # Asegurarse que el df es tipo DataFrame
        transacciones_activas: list[dict] = json.loads(self._config.TRANSACCIONES_ACTIVAS)
        columnas_adicionales: list[dict] = json.loads(self._config.COLUMNAS_ADICIONALES_REPORTE)
        columnas = [*transacciones_activas, *columnas_adicionales]

        df = self._insertar_columnas_adicionales(df, columnas)
        insertar_info = InsertarDatosEnColumnas(self._config, self._db, self._esquema)
        df = insertar_info.ejecutar(df)  # Insertar información en las columnas según configuración

        # Crear un pipe line para realizar normalizaciones según correspondan
        df = (
            df.pipe(self._normalizar_campo_usuario_creador)  # Para los valores que no aparezcan
            .pipe(self._normalizar_columnas)  # Normalizar nombre y columnas no necesarias
            .pipe(self._normalizar_tipos_numericos)  # Convierte todas la columnas a tipo numérico
        )

        for columna in ColFechas:
            if columna not in df.columns:
                logger.warning("La columna %s no existe en el DataFrame", columna)
                raise ErrorRpa(f"La columna {columna} no existe en el DataFrame")

            df = self._desglozar_columnas(df, columna)

        df.to_excel(
            self._informe,
            index=False,
            sheet_name=self._config.NOMBRE_HOJA_INFORME_FINAL,
            engine="xlsxwriter",
        )
        logger.info("Informe final guardado en: %s", self._informe)
        self._utilsdb.actualizar_contexto_hu(
            self.codigo_hu, self._id_ticket, {"ruta": str(self._informe)}
        )

    def _normalizar_columnas(self, df: pd.DataFrame) -> pd.DataFrame:
        # Eliminar columnas no necesarias según configuración y normalizar nombres de columnas
        columnas_a_suprimir = self._config.COLUMNAS_A_SUPRIMIR_INFORME
        df = df.drop(columns=columnas_a_suprimir, errors="ignore")
        # Normalizar nombres de columnas según configuración
        nombres_normalizados = json.loads(self._config.NOMBRES_COLUMNAS_NORMALIZADOS)
        df = df.rename(columns=nombres_normalizados)
        return df

    def _normalizar_campo_usuario_creador(self, df: pd.DataFrame) -> pd.DataFrame:
        mask = df["usuario_creacion"].isna() | df["usuario_creacion"].isin(["", "-"])
        df.loc[mask, "usuario_creacion"] = df.loc[mask, "usuario_ingreso"]
        return df

    def _normalizar_tipos_numericos(self, df: pd.DataFrame) -> pd.DataFrame:
        return df.apply(lambda col: pd.to_numeric(col, errors="coerce").fillna(col))

    @property
    def _informe(self) -> Path:
        fecha = self._utilsdb._consultar_fecha_programacion(id_ticket=self._id_ticket)

        nombre_base = self._config.NOMBRE_INFORME_FINAL
        if self._informe_extemporaneo:
            nombre_base += "_EXTM"

        nombre = nombre_base + "_{fecha}".format(fecha=fecha.strftime("%d%m%Y"))
        return Path(self._config.RUTA_OUTPUT) / f"{nombre}.xlsx"

    @property
    def ruta_reporte(self) -> Path:
        # Si la ruta del reporte se construye más de una vez; modificar este patrón
        reporte = self._contexto_previo["depuracion"]["ruta"]
        return Path(reporte)

    # Metodos privados para construcción del informe base
    def _obtener_id_ticket(self) -> int:
        ctx_ejecucion = self._contexto_app.ctx_ejecucion
        if ctx_ejecucion is None:
            raise ValueError("El contexto de ejecución no puede ser None.")

        return ctx_ejecucion.id_ticket

    def _obtener_contexto_previo(self) -> dict:
        contexto: str | None = self._utilsdb.obtener_contexto_hu("HU03", self._id_ticket)
        return json.loads(contexto or "{}")

    def _insertar_columnas_adicionales(
        self, df: pd.DataFrame, transacciones: list[dict], valores: list | None = None
    ) -> pd.DataFrame:
        if not transacciones:
            logger.warning("No se encontraron transacciones gestionadas en el contexto previo")
            raise ErrorRpa("No se encontraron transacciones gestionadas en el contexto previo")

        for columna in sorted(transacciones, key=lambda x: x["indice"]):
            nombre, indice = columna["nombre"], columna["indice"]
            if nombre in df.columns:
                logger.info("La columna %s ya existe en el DF, se omite su inserción", nombre)
                continue
            df.insert(indice, nombre, valores)
            logger.info("Columna %s insertada en la posición %d", nombre, indice)

        return df

    def _desglozar_columnas(self, df: pd.DataFrame, columna: str) -> pd.DataFrame:
        mapper = {1: "Dia", 2: "Mes", 3: "Año"}  # Espacio necesasrio, evitar colición de nombres
        if columna == ColFechas.FECHA_VALOR:  # Dependiendo de la columna que se desgloza
            mapper = {1: "D", 2: "M", 3: "A"}

        df_desglosado = df[columna].str.split(".", expand=True)
        df_desglosado.columns = [f"{mapper[i + 1]}" for i in range(df_desglosado.shape[1])]
        # Se asegura de tener un formato con al menos 2 numeros enteros -> Ej: 01, 02, 03, ..., 10
        df_desglosado = df_desglosado.apply(lambda serie: serie.str.strip().str.zfill(2))
        posicion = df.columns.get_loc(columna)
        posicion = posicion + 1 if isinstance(posicion, int) else -1

        for nombre_columna in reversed(df_desglosado.columns):
            df.insert(posicion, nombre_columna, df_desglosado[nombre_columna])

        return df
