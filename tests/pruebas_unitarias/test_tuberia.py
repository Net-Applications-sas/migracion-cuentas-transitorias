"""Pruebas para el orquestador Tuberia."""

from unittest.mock import MagicMock

from app.aplicacion.notificaciones.servicio_notificacion import ServicioNotificacion
from app.aplicacion.tuberia import Tuberia
from app.dominio.configuracion import Configuracion, ConfiguracionApp


class TestTuberia:
    def test_ejecutar_con_historias_exitosas_retorna_0(
        self,
        historia_ok: MagicMock,
        notificador: ServicioNotificacion,
        configuracion_app: ConfiguracionApp,
        config_raiz: Configuracion,
    ) -> None:
        tuberia = Tuberia(
            historias_usuario=[historia_ok, historia_ok],
            notificador=notificador,
            config=configuracion_app,
            config_raiz=config_raiz,
        )

        codigo = tuberia.ejecutar()

        assert codigo == 0

    def test_ejecutar_con_historia_fallida_retorna_1(
        self,
        historia_ok: MagicMock,
        historia_error: MagicMock,
        notificador: ServicioNotificacion,
        configuracion_app: ConfiguracionApp,
        config_raiz: Configuracion,
    ) -> None:
        tuberia = Tuberia(
            historias_usuario=[historia_ok, historia_error, historia_ok],
            notificador=notificador,
            config=configuracion_app,
            config_raiz=config_raiz,
        )

        codigo = tuberia.ejecutar()

        assert codigo == 1

    def test_se_detiene_tras_primer_error(
        self,
        notificador: ServicioNotificacion,
        configuracion_app: ConfiguracionApp,
        config_raiz: Configuracion,
    ) -> None:
        """Verifica que después de un error no se ejecuten más historias."""

        ejecutadas: list[str] = []

        class RastreoOk:
            nombre = "Ok"

            def ejecutar(self) -> None:
                ejecutadas.append("ok")

        class RastreoError:
            nombre = "Error"

            def ejecutar(self) -> None:
                ejecutadas.append("error")
                msg = "falló"
                raise ValueError(msg)

        tuberia = Tuberia(
            historias_usuario=[RastreoOk(), RastreoError(), RastreoOk()],
            notificador=notificador,
            config=configuracion_app,
            config_raiz=config_raiz,
        )

        tuberia.ejecutar()

        assert ejecutadas == ["ok", "error"]  # la tercera no se ejecuta

    def test_notificacion_inicio_enviada(
        self,
        historia_ok: MagicMock,
        notificador: ServicioNotificacion,
        mock_remitente: MagicMock,
        configuracion_app: ConfiguracionApp,
        config_raiz: Configuracion,
    ) -> None:
        tuberia = Tuberia(
            historias_usuario=[historia_ok],
            notificador=notificador,
            config=configuracion_app,
            config_raiz=config_raiz,
        )

        tuberia.ejecutar()

        assert mock_remitente.enviar.call_count >= 1

    def test_notificacion_error_enviada(
        self,
        historia_error: MagicMock,
        notificador: ServicioNotificacion,
        mock_remitente: MagicMock,
        configuracion_app: ConfiguracionApp,
        config_raiz: Configuracion,
    ) -> None:
        tuberia = Tuberia(
            historias_usuario=[historia_error],
            notificador=notificador,
            config=configuracion_app,
            config_raiz=config_raiz,
        )

        tuberia.ejecutar()

        # Debería haber al menos 2 envíos: inicio y error
        assert mock_remitente.enviar.call_count >= 2

    def test_notificacion_fin_enviada(
        self,
        historia_ok: MagicMock,
        notificador: ServicioNotificacion,
        mock_remitente: MagicMock,
        configuracion_app: ConfiguracionApp,
        config_raiz: Configuracion,
    ) -> None:
        tuberia = Tuberia(
            historias_usuario=[historia_ok],
            notificador=notificador,
            config=configuracion_app,
            config_raiz=config_raiz,
        )

        tuberia.ejecutar()

        # Debería haber 2 envíos: inicio y completado
        assert mock_remitente.enviar.call_count == 2

    def test_sin_historias_no_falla(
        self,
        notificador: ServicioNotificacion,
        configuracion_app: ConfiguracionApp,
        config_raiz: Configuracion,
    ) -> None:
        tuberia = Tuberia(
            historias_usuario=[],
            notificador=notificador,
            config=configuracion_app,
            config_raiz=config_raiz,
        )

        codigo = tuberia.ejecutar()

        assert codigo == 0
