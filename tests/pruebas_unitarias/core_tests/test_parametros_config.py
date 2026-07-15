"""Pruebas para ConfiguracionApp (validación/conversión) y ConexionBasedatos."""

from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from app.aplicacion.funciones.parametros_config import ConexionBasedatos
from app.dominio.configuracion import ConfiguracionApp

# ===========================================================================
# ConfiguracionApp — validación y conversión automática
# ===========================================================================


class TestConfiguracionApp:
    def test_campos_requeridos(self):
        """Todos los campos declarados son obligatorios."""
        with pytest.raises(ValidationError):
            ConfiguracionApp()  # type: ignore[call-arg]

    def test_conversion_bool_desde_string_true(self):
        """Strings true/1/si se convierten a bool True."""
        config = ConfiguracionApp.model_validate(_minimo(DEPURAR_LOGS="true"))
        assert config.DEPURAR_LOGS is True

    @pytest.mark.parametrize(
        "valor_bruto", ["true", "1", "si", "sí", "yes", "True", "SI"]
    )
    def test_conversion_bool_variantes_true(self, valor_bruto: str):
        config = ConfiguracionApp.model_validate(_minimo(DEPURAR_LOGS=valor_bruto))
        assert config.DEPURAR_LOGS is True

    @pytest.mark.parametrize("valor_bruto", ["false", "0", "no", "False", "NO"])
    def test_conversion_bool_variantes_false(self, valor_bruto: str):
        config = ConfiguracionApp.model_validate(_minimo(DEPURAR_LOGS=valor_bruto))
        assert config.DEPURAR_LOGS is False

    def test_conversion_lista_desde_string(self):
        """Strings separados por pipe se convierten a list[str]."""
        config = ConfiguracionApp.model_validate(
            _minimo(TABLAS_BASEDATOS="tabla1|tabla2|tabla3")
        )
        assert config.TABLAS_BASEDATOS == ["tabla1", "tabla2", "tabla3"]

    def test_conversion_lista_un_elemento(self):
        """Un solo elemento sin pipe produce lista de un elemento."""
        config = ConfiguracionApp.model_validate(
            _minimo(TABLAS_BASEDATOS="unica_tabla")
        )
        assert config.TABLAS_BASEDATOS == ["unica_tabla"]

    def test_conversion_int_desde_string(self):
        """Strings numéricos se convierten a int automáticamente."""
        config = ConfiguracionApp.model_validate(_minimo(CANTIDAD_INTENTOS="5"))
        assert config.CANTIDAD_INTENTOS == 5
        assert isinstance(config.CANTIDAD_INTENTOS, int)

    def test_conversion_int_desde_int(self):
        """Valores int no requieren conversion."""
        config = ConfiguracionApp.model_validate(_minimo(CANTIDAD_INTENTOS=5))
        assert config.CANTIDAD_INTENTOS == 5

    def test_parametro_desconocido_se_ignora(self):
        """Un campo que no existe en ConfiguracionApp no causa error."""
        data = _minimo(CANTIDAD_INTENTOS="3")
        data["PARAMETRO_INEXISTENTE"] = "basura"
        config = ConfiguracionApp.model_validate(data)
        assert config.CANTIDAD_INTENTOS == 3
        assert not hasattr(config, "PARAMETRO_INEXISTENTE")

    def test_creacion_directa(self):
        """Se puede instanciar directamente con tipos nativos."""
        config = ConfiguracionApp(
            CANTIDAD_INTENTOS=3,
            DELAY_ALTO=10,
            DELAY_BAJO=1,
            DELAY_MEDIO=5,
            DEPURAR_LOGS=True,
            FOLDER_LOCAL="/tmp/rpa",
            LOGS_AUDITORIA="audit",
            NOTIFICACION_ERROR="err",
            NOTIFICACION_FIN="fin",
            NOTIFICACION_INICIO="ini",
            NICKNAME_PROCESO="bot",
            NIVEL_LOG="INFO",
            NOMBRE_PROCESO="P",
            RUTA_TEMPORALES="tmp",
            SCREENSHOTS="shots",
            TIEMPO_DIAS_DEPURAR_LOG=30,
            TABLAS_BASEDATOS=["a", "b"],
        )
        assert config.CANTIDAD_INTENTOS == 3
        assert config.TABLAS_BASEDATOS == ["a", "b"]

    def test_acceso_a_todos_los_campos(self, configuracion_app: ConfiguracionApp):
        """Verifica que la fixture tenga todos los campos accesibles."""
        cfg = configuracion_app
        assert cfg.CANTIDAD_INTENTOS == 3
        assert cfg.DELAY_ALTO == 10
        assert cfg.DELAY_BAJO == 1
        assert cfg.DELAY_MEDIO == 5
        assert cfg.DEPURAR_LOGS is False
        assert cfg.FOLDER_LOCAL == "C:\\RPA\\temp"
        assert cfg.LOGS_AUDITORIA == "auditoria"
        assert cfg.NOTIFICACION_ERROR == "Error en el proceso"
        assert cfg.NOTIFICACION_FIN == "Fin del proceso"
        assert cfg.NOTIFICACION_INICIO == "Inicio del proceso"
        assert cfg.NICKNAME_PROCESO == "BotRPA"
        assert cfg.NIVEL_LOG == "INFO"
        assert cfg.NOMBRE_PROCESO == "Migración Cuentas Transitorias"
        assert cfg.RUTA_TEMPORALES == "archivos_temporales"
        assert cfg.SCREENSHOTS == "capturas"
        assert cfg.TIEMPO_DIAS_DEPURAR_LOG == 30
        assert cfg.TABLAS_BASEDATOS == ["tabla1", "tabla2"]


# ===========================================================================
# Helpers
# ===========================================================================


def _minimo(**kwargs) -> dict[str, object]:
    """Retorna un dict con valores mínimos para todos los campos requeridos
    de ConfiguracionApp, sobrescribiendo los que se pasen como kwargs."""
    base: dict[str, object] = {
        "CANTIDAD_INTENTOS": "3",
        "DELAY_ALTO": "10",
        "DELAY_BAJO": "1",
        "DELAY_MEDIO": "5",
        "DEPURAR_LOGS": "false",
        "FOLDER_LOCAL": "/tmp/rpa",
        "LOGS_AUDITORIA": "auditoria",
        "NOTIFICACION_ERROR": "Error",
        "NOTIFICACION_FIN": "Fin",
        "NOTIFICACION_INICIO": "Inicio",
        "NICKNAME_PROCESO": "bot",
        "NIVEL_LOG": "INFO",
        "NOMBRE_PROCESO": "Proceso",
        "RUTA_TEMPORALES": "temp",
        "SCREENSHOTS": "shots",
        "TIEMPO_DIAS_DEPURAR_LOG": "30",
        "TABLAS_BASEDATOS": "a|b",
    }
    base.update(kwargs)
    return base


# ===========================================================================
# ConexionBasedatos — integración con mock de base de datos
# ===========================================================================


class TestConexionBasedatos:
    def test_obtener_base_datos_config(
        self, mock_base_datos: MagicMock, config_raiz: MagicMock
    ):
        """Debe retornar ConfiguracionApp con valores convertidos."""
        mock_base_datos.seleccionar.return_value = [
            ("CANTIDAD_INTENTOS", "3"),
            ("DELAY_ALTO", "10"),
            ("DELAY_BAJO", "1"),
            ("DELAY_MEDIO", "5"),
            ("DEPURAR_LOGS", "true"),
            ("FOLDER_LOCAL", "/tmp/rpa"),
            ("LOGS_AUDITORIA", "auditoria"),
            ("NOTIFICACION_ERROR", "Error"),
            ("NOTIFICACION_FIN", "Fin"),
            ("NOTIFICACION_INICIO", "Inicio"),
            ("NICKNAME_PROCESO", "BotRPA"),
            ("NIVEL_LOG", "INFO"),
            ("NOMBRE_PROCESO", "Proceso"),
            ("RUTA_TEMPORALES", "temp"),
            ("SCREENSHOTS", "shots"),
            ("TIEMPO_DIAS_DEPURAR_LOG", "30"),
            ("TABLAS_BASEDATOS", "tabla1|tabla2"),
        ]
        conexion = ConexionBasedatos(
            configuracion=config_raiz, base_datos=mock_base_datos
        )
        config = conexion.obtener_base_datos_config()
        assert isinstance(config, ConfiguracionApp)
        assert config.CANTIDAD_INTENTOS == 3
        assert config.DEPURAR_LOGS is True
        assert config.TABLAS_BASEDATOS == ["tabla1", "tabla2"]

    def test_obtener_base_datos_config_sin_datos_lanza_error(
        self, mock_base_datos: MagicMock, config_raiz: MagicMock
    ):
        """Sin filas en BD debe lanzar ValueError."""
        mock_base_datos.seleccionar.return_value = []
        conexion = ConexionBasedatos(
            configuracion=config_raiz, base_datos=mock_base_datos
        )
        with pytest.raises(ValueError, match="No se encontraron parámetros"):
            conexion.obtener_base_datos_config()

    def test_obtener_base_datos_config_con_parametros_invalidos(
        self, mock_base_datos: MagicMock, config_raiz: MagicMock
    ):
        """Si falta un campo requerido debe lanzar ValueError."""
        mock_base_datos.seleccionar.return_value = [
            ("CANTIDAD_INTENTOS", "3"),
        ]
        conexion = ConexionBasedatos(
            configuracion=config_raiz, base_datos=mock_base_datos
        )
        with pytest.raises(ValueError, match="Configuración inválida"):
            conexion.obtener_base_datos_config()

    def test_obtener_correos_notificacion(
        self, mock_base_datos: MagicMock, config_raiz: MagicMock
    ):
        """Debe retornar lista de correos."""
        mock_base_datos.seleccionar.return_value = [
            ("admin@test.com",),
            ("bot@test.com",),
        ]
        conexion = ConexionBasedatos(
            configuracion=config_raiz, base_datos=mock_base_datos
        )
        correos = conexion.obtener_correos_notificacion()
        assert correos == ["admin@test.com", "bot@test.com"]

    def test_obtener_correos_notificacion_sin_correos_lanza_error(
        self, mock_base_datos: MagicMock, config_raiz: MagicMock
    ):
        """Sin filas en correos debe lanzar ValueError."""
        mock_base_datos.seleccionar.return_value = []
        conexion = ConexionBasedatos(
            configuracion=config_raiz, base_datos=mock_base_datos
        )
        with pytest.raises(ValueError, match="Error en la obtención de correos"):
            conexion.obtener_correos_notificacion()

    def test_consulta_usa_esquema_correcto(
        self, mock_base_datos: MagicMock, config_raiz: MagicMock
    ):
        """La consulta SQL debe incluir el esquema configurado."""
        config_raiz.base_datos.esquema = "mi_esquema"
        mock_base_datos.seleccionar.return_value = [
            ("CANTIDAD_INTENTOS", "3"),
            ("DELAY_ALTO", "10"),
            ("DELAY_BAJO", "1"),
            ("DELAY_MEDIO", "5"),
            ("DEPURAR_LOGS", "false"),
            ("FOLDER_LOCAL", "/tmp/rpa"),
            ("LOGS_AUDITORIA", "auditoria"),
            ("NOTIFICACION_ERROR", "Error"),
            ("NOTIFICACION_FIN", "Fin"),
            ("NOTIFICACION_INICIO", "Inicio"),
            ("NICKNAME_PROCESO", "bot"),
            ("NIVEL_LOG", "INFO"),
            ("NOMBRE_PROCESO", "Proceso"),
            ("RUTA_TEMPORALES", "temp"),
            ("SCREENSHOTS", "shots"),
            ("TIEMPO_DIAS_DEPURAR_LOG", "30"),
            ("TABLAS_BASEDATOS", "a|b"),
        ]
        conexion = ConexionBasedatos(
            configuracion=config_raiz, base_datos=mock_base_datos
        )
        conexion.obtener_base_datos_config()
        consulta_usada = mock_base_datos.seleccionar.call_args[1]["consulta"]
        assert "mi_esquema" in consulta_usada
