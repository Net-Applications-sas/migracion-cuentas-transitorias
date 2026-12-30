"""Esquema de configuración de la aplicación."""

from dataclasses import dataclass
from typing import get_type_hints

from pydantic import BaseModel, ConfigDict, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.dominio.entidades.base_datos import ModeloBaseDatos
from app.dominio.entidades.correo import ConfigRemitenteCorreo
from app.dominio.entidades.sap import ConfigCredencialesSap

_VALORES_VERDADEROS = {"true", "1", "si", "sí", "yes"}
_VALORES_FALSOS = {"false", "0", "no"}


@dataclass(frozen=True, slots=True)
class ConfigLogging:
    carpeta_raiz: str
    mensaje_inicio: str
    mensaje_final: str


class ConfiguracionRoot(BaseSettings):
    base_datos: ModeloBaseDatos
    logs: ConfigLogging
    ews: ConfigRemitenteCorreo
    sap: ConfigCredencialesSap

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", env_nested_delimiter="__"
    )


class ConfiguracionApp(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    root: ConfiguracionRoot
    ### Inicio configuración de parametros para casting desde la base de datos ###
    # Ultima versión principal de la aplicación (para control de versiones)
    CANTIDAD_INTENTOS: int
    DELAY_ALTO: int
    DELAY_BAJO: int
    DELAY_MEDIO: int
    DEPURAR_LOGS: bool
    FOLDER_LOCAL: str
    LOGS_AUDITORIA: str
    NOTIFICACION_ERROR: str
    NOTIFICACION_FIN: str
    NOTIFICACION_INICIO: str
    NICKNAME_PROCESO: str
    NIVEL_LOG: str
    NOMBRE_PROCESO: str
    RUTA_TEMPORALES: str
    SCREENSHOTS: str
    TIEMPO_DIAS_DEPURAR_LOG: int
    HOJAS_INSUMO: list[str]
    RUTA_INPUT: str
    RUTA_OUTPUT: str
    NOMBRE_INSUMO: str
    EJECUTABLE_SAP: str
    TRANSACCION_REPORTE: str
    CUENTA_MAYOR: str
    HISTORIAS_ACTIVAS: list[str]
    LAYOUT_TRANSITORIA: str
    CUENTA_TRANSITORIA: str
    TRANSACCION_HISTORIAL: str
    TIEMPO_PROGRAMACION: int
    ESPERA_REPORTE: int
    FILAS_NO_NECESARIAS_REPORTE: int
    COLUMNAS_REPORTE_TRANSITORIA: list[str]
    NOMBRE_HOJA_REPORTE_LIMPIO: str
    NOMBRE_HOJA_CORREOS: str
    NOMBRE_TABLA_CORREOS: str
    TRANSACCION_SE: str
    NOMBRE_TMP_TX: str
    TRANSACCIONES_ACTIVAS: str
    COLUMNAS_ADICIONALES_REPORTE: str
    NOMBRE_HOJA_PROPMULT: str
    NOMBRE_HOJA_UNIDAD_DETALLADA: str
    NOMBRE_HOJA_SUBDIVISION: str
    NOMBRE_INFORME_FINAL: str
    NOMBRE_HOJA_INFORME_FINAL: str
    MENSAJE_NOTIFICACION_INICIO: str
    MENSAJE_NOTIFICACION_FINAL: str
    MENSAJE_NOTIFICACION_ERROR: str
    COLUMNAS_A_SUPRIMIR_INFORME: list[str]
    NOMBRE_HOJA_CALENDARIO: str
    COLS_REPORTES: list[str]
    NOTIFICACION_ERROR_REPORTE: str
    MENSAJE_NOTIFICACION_ERROR_REPORTE: str
    HORAS_CONSULTA_TICKET: int
    NOMBRES_COLUMNAS_NORMALIZADOS: str
    # Ultima versión principal de la aplicación (para control de versiones)
    MONEDA_PLANTILLA: str
    ID_PROCESO: str
    NUMERO_CUENTA: str
    TX_CARGAR_COMPENSACIONES: str
    TX_EJECUTAR_COMPENSACIONES: str
    PREFIJO_FICHERO: str
    FORMATO_TRANSFERENCIA: str
    CANTIDAD_INTENTOS_COMPENSACIONES: int
    MSG_COMPENSACIONES: str
    ASUNTO_COMPENSACIONES: str
    ### Fin configuración de parametros para casting desde la base de datos ##

    @model_validator(mode="before")
    @classmethod
    def _normalizar_valores_crudos(cls, data: object) -> object:
        """Recorre TODOS los campos del modelo según su tipo declarado
        y convierte texto crudo de la DB al formato que Pydantic espera:

        - bool  -> reconoce 'si'/'sí' además de lo que Pydantic ya entiende
        - list[str] -> convierte 'a|b|c' -> ['a', 'b', 'c']

        Escala automáticamente: no importa si agregas 3 o 300 campos
        bool/list, este único validador los cubre a todos.
        """
        if not isinstance(data, dict):
            return data

        tipos = get_type_hints(cls)
        resultado = dict(data)

        for nombre_campo, tipo in tipos.items():
            if nombre_campo not in resultado:
                continue

            valor = resultado[nombre_campo]
            if not isinstance(valor, str):
                continue  # ya no es texto crudo, se deja como está

            if tipo is bool:
                resultado[nombre_campo] = cls._a_booleano(valor)
            elif tipo == list[str]:
                resultado[nombre_campo] = cls._a_lista(valor)

        return resultado

    @staticmethod
    def _a_booleano(valor: str) -> object:
        valor_normalizado = valor.strip().lower()
        if valor_normalizado in _VALORES_VERDADEROS:
            return True
        if valor_normalizado in _VALORES_FALSOS:
            return False
        return valor  # deja que Pydantic falle con su propio mensaje si es inválido

    @staticmethod
    def _a_lista(valor: str) -> list[str]:
        return [item.strip() for item in valor.split("|") if item.strip()]
