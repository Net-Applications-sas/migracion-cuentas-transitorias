"""Pruebas para el servicio de notificaciones y la plantilla HTML."""

from unittest.mock import MagicMock

import pytest

from app.aplicacion.notificaciones.mensajes import RUTA_PLANTILLA, obtener_html
from app.aplicacion.notificaciones.servicio_notificacion import ServicioNotificacion
from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.correo import Correo


class TestPlantillaHTML:
    def test_plantilla_existe(self):
        """Verifica que el archivo de plantilla exista en disco."""
        assert RUTA_PLANTILLA.exists(), (
            f"No se encuentra la plantilla en {RUTA_PLANTILLA}"
        )

    def test_obtener_html_retorna_string(self):
        """La función renderiza la plantilla y devuelve HTML."""
        html = obtener_html(
            titulo="Prueba",
            descripcion="Descripción de prueba",
            estado="pendiente",
            nombre="ProcesoTest",
            apodo="BotTest",
        )
        assert isinstance(html, str)
        assert len(html) > 50

    @pytest.mark.parametrize("estado", ["pendiente", "error", "completado"])
    def test_obtener_html_incluye_estado(self, estado: str):
        """El HTML renderizado contiene el estado indicado."""
        html = obtener_html(
            titulo="Test",
            descripcion="Algo",
            estado=estado,
            nombre="P",
            apodo="B",
        )
        assert estado in html

    def test_obtener_html_incluye_titulo(self):
        html = obtener_html(
            titulo="Título Importante",
            descripcion="Detalle",
            estado="pendiente",
            nombre="P",
            apodo="B",
        )
        assert "Título Importante" in html

    def test_obtener_html_incluye_nombre_proceso(self):
        html = obtener_html(
            titulo="T",
            descripcion="D",
            estado="error",
            nombre="MiProcesoRPA",
            apodo="Bot",
        )
        assert "MiProcesoRPA" in html


class TestServicioNotificacion:
    def test_notificar_envia_correo(
        self,
        mock_remitente: MagicMock,
        configuracion_app: ConfiguracionApp,
    ) -> None:
        servicio = ServicioNotificacion(
            remitente=mock_remitente,
            config=configuracion_app,
            para=["destino@test.com"],
        )

        servicio.notificar(
            asunto="Alerta",
            detalles="Todo correcto",
            estado="completado",
        )

        mock_remitente.enviar.assert_called_once()
        correo_enviado: Correo = mock_remitente.enviar.call_args[0][0]
        assert isinstance(correo_enviado, Correo)
        assert "Alerta" in correo_enviado.asunto

    def test_notificar_con_copia(
        self,
        mock_remitente: MagicMock,
        configuracion_app: ConfiguracionApp,
    ) -> None:
        servicio = ServicioNotificacion(
            remitente=mock_remitente,
            config=configuracion_app,
            para=["a@test.com"],
            cc=["jefe@test.com"],
        )

        servicio.notificar(
            asunto="Info",
            detalles="Detalle",
            estado="pendiente",
        )

        correo_enviado: Correo = mock_remitente.enviar.call_args[0][0]
        assert "jefe@test.com" in (correo_enviado.cc or [])

    def test_error_envio_no_interrumpe(
        self,
        mock_remitente: MagicMock,
        configuracion_app: ConfiguracionApp,
    ) -> None:
        """Si el envío falla, el servicio no debe lanzar excepción."""
        mock_remitente.enviar.side_effect = RuntimeError("Fallo de red")

        servicio = ServicioNotificacion(
            remitente=mock_remitente,
            config=configuracion_app,
            para=["a@test.com"],
        )

        # No debe lanzar excepción
        servicio.notificar(asunto="Test", detalles="Fallo", estado="error")

    def test_notificar_incluye_html(
        self,
        mock_remitente: MagicMock,
        configuracion_app: ConfiguracionApp,
    ) -> None:
        servicio = ServicioNotificacion(
            remitente=mock_remitente,
            config=configuracion_app,
            para=["a@test.com"],
        )

        servicio.notificar(
            asunto="HTML Test",
            detalles="<b>contenido</b>",
            estado="completado",
        )

        correo_enviado: Correo = mock_remitente.enviar.call_args[0][0]
        assert (
            "<html" in correo_enviado.cuerpo.lower()
            or "<!DOCTYPE" in correo_enviado.cuerpo
        )
