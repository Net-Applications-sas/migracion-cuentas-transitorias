"""Fixtures compartidos para todas las pruebas unitarias."""

from unittest.mock import MagicMock, create_autospec

import pytest

from app.aplicacion.notificaciones.servicio_notificacion import ServicioNotificacion
from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.correo import Correo
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.dominio.puertos.correo import RemitenteCorreo
from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario

# ---------------------------------------------------------------------------
# Mocks de infraestructura
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_remitente() -> MagicMock:
    """Remitente de correo simulado (no envía correos reales)."""
    return create_autospec(RemitenteCorreo, instance=True)


@pytest.fixture
def mock_base_datos() -> MagicMock:
    """Adaptador de base de datos simulado con `seleccionar`."""
    bd = create_autospec(PuertoBaseDatos, instance=True)
    bd.seleccionar.return_value = []  # por defecto sin filas
    return bd


@pytest.fixture
def config_raiz() -> MagicMock:
    """Configuracion (desde .env) simulada para pruebas."""
    cfg = MagicMock()
    cfg.base_datos = MagicMock()
    cfg.base_datos.esquema = "mig_cuentas_transitorias"
    cfg.logs = MagicMock()
    cfg.logs.mensaje_inicio = "Inicio de prueba"
    return cfg


# ---------------------------------------------------------------------------
# Configuración de ejemplo (ConfiguracionApp)
# ---------------------------------------------------------------------------


@pytest.fixture
def configuracion_app() -> ConfiguracionApp:
    """Instancia de ConfiguracionApp típica cargada desde BD."""
    return ConfiguracionApp(
        CANTIDAD_INTENTOS=3,
        DELAY_ALTO=10,
        DELAY_BAJO=1,
        DELAY_MEDIO=5,
        DEPURAR_LOGS=False,
        FOLDER_LOCAL="C:\\RPA\\temp",
        LOGS_AUDITORIA="auditoria",
        NOTIFICACION_ERROR="Error en el proceso",
        NOTIFICACION_FIN="Fin del proceso",
        NOTIFICACION_INICIO="Inicio del proceso",
        NICKNAME_PROCESO="BotRPA",
        NIVEL_LOG="INFO",
        NOMBRE_PROCESO="Migración Cuentas Transitorias",
        RUTA_TEMPORALES="archivos_temporales",
        SCREENSHOTS="capturas",
        TIEMPO_DIAS_DEPURAR_LOG=30,
        TABLAS_BASEDATOS=["tabla1", "tabla2"],
    )


# ---------------------------------------------------------------------------
# Servicio de notificación simulado
# ---------------------------------------------------------------------------


@pytest.fixture
def notificador(
    mock_remitente: MagicMock,
    configuracion_app: ConfiguracionApp,
) -> ServicioNotificacion:
    """Servicio de notificación configurado con remitente mock."""
    return ServicioNotificacion(
        remitente=mock_remitente,
        config=configuracion_app,
        para=["test@example.com"],
    )


# ---------------------------------------------------------------------------
# Correo de ejemplo
# ---------------------------------------------------------------------------


@pytest.fixture
def correo_ejemplo() -> Correo:
    """Correo de prueba con valores típicos."""
    return Correo(
        asunto="Asunto de prueba",
        cuerpo="<p>Cuerpo HTML</p>",
        para=["destino@example.com"],
        cc=["copia@example.com"],
        adjuntos=["reporte.pdf"],
    )


# ---------------------------------------------------------------------------
# Historias de usuario de ejemplo
# ---------------------------------------------------------------------------


class HistoriaExitosa(HistoriaUsuario):
    """Historia de usuario que siempre se ejecuta sin errores."""

    def ejecutar(self) -> None:
        pass


class HistoriaFallida(HistoriaUsuario):
    """Historia de usuario que siempre lanza una excepción."""

    def ejecutar(self) -> None:
        msg = "Error simulado de prueba"
        raise ValueError(msg)


@pytest.fixture
def historia_ok() -> HistoriaExitosa:
    return HistoriaExitosa()


@pytest.fixture
def historia_error() -> HistoriaFallida:
    return HistoriaFallida()
