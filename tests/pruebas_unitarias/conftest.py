"""Fixtures compartidos para todas las pruebas unitarias."""

from unittest.mock import MagicMock, create_autospec

import pytest

from app.aplicacion.funciones.parametros_config import DiccionarioConfig
from app.aplicacion.notificaciones.servicio_notificacion import ServicioNotificacion
from app.dominio.entidades.correo import Correo
from app.dominio.puertos.base_datos import CursorBaseDatos, PuertoBaseDatos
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
def mock_cursor() -> MagicMock:
    """Cursor de base de datos simulado que retorna filas de ejemplo."""
    cursor = MagicMock(spec=CursorBaseDatos)
    cursor.obtener_todas.return_value = [("valor1", "STRING"), ("valor2", "INT")]
    return cursor


@pytest.fixture
def mock_base_datos(mock_cursor: MagicMock) -> MagicMock:
    """Adaptador de base de datos simulado."""
    bd = create_autospec(PuertoBaseDatos, instance=True)
    bd.conectar.return_value = mock_cursor
    return bd


# ---------------------------------------------------------------------------
# Configuración de ejemplo
# ---------------------------------------------------------------------------


@pytest.fixture
def config_dict() -> DiccionarioConfig:
    """Diccionario de configuración típico cargado desde BD."""
    return {
        "MensajeNotificacionInicio": "Inicio del proceso",
        "MensajeNotificacionError": "Error en el proceso",
        "MensajeNotificacionFin": "Fin del proceso",
        "NombreFormalProceso": "Migración Cuentas Transitorias",
        "NickNameProceso": "BotRPA",
        "FolderLocal": "C:\\RPA\\temp",
        "RutaTemporales": "archivos_temporales",
    }


# ---------------------------------------------------------------------------
# Servicio de notificación simulado
# ---------------------------------------------------------------------------


@pytest.fixture
def notificador(
    mock_remitente: MagicMock, config_dict: DiccionarioConfig
) -> ServicioNotificacion:
    """Servicio de notificación configurado con remitente mock."""
    return ServicioNotificacion(
        remitente=mock_remitente,
        config=config_dict,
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
