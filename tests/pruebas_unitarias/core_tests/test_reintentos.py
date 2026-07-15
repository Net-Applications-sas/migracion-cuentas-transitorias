"""Pruebas para el decorador reintentar."""

from unittest.mock import patch

import pytest

from app.libreria.reintentos import reintentar


class TestReintentar:
    def test_exito_en_primer_intento(self):
        """La función se ejecuta correctamente al primer intento."""

        @reintentar(veces=3)
        def funcion_ok() -> str:
            return "ok"

        assert funcion_ok() == "ok"

    def test_exito_tras_reintentos(self):
        """La función falla dos veces y luego funciona."""

        contador = 0

        @reintentar(veces=3)
        def funcion_inestable() -> str:
            nonlocal contador
            contador += 1
            if contador < 3:
                msg = f"Fallo en intento {contador}"
                raise ValueError(msg)
            return "exito"

        assert funcion_inestable() == "exito"
        assert contador == 3

    def test_siempre_falla_lanza_excepcion(self):
        """La función siempre falla, se lanza la última excepción."""

        @reintentar(veces=2)
        def funcion_mala() -> None:
            raise RuntimeError("Error permanente")

        with pytest.raises(RuntimeError, match="Error permanente"):
            funcion_mala()

    def test_reintenta_solo_excepcion_especifica(self):
        """Solo reintenta si la excepción coincide con las especificadas."""

        @reintentar(veces=2, excepciones=(ValueError,))
        def funciona() -> None:
            raise TypeError("No debería reintentar")

        with pytest.raises(TypeError):
            funciona()

    def test_log_en_cada_fallo(self):
        """Cada intento fallido se registra en el logger."""

        contador = 0

        @reintentar(veces=2)
        def falla() -> None:
            nonlocal contador
            contador += 1
            msg = f"Intento {contador} falló"
            raise ValueError(msg)

        with patch("app.libreria.reintentos.logger") as mock_logger:
            with pytest.raises(ValueError):
                falla()

            # Debe haber al menos un warning de logger por cada fallo
            assert mock_logger.warning.call_count >= 2

    def test_no_reintenta_con_veces_1(self):
        """Con veces=1 solo se ejecuta una vez, sin reintento."""

        contador = 0

        @reintentar(veces=1)
        def falla() -> None:
            nonlocal contador
            contador += 1
            raise ValueError("fallo")

        with pytest.raises(ValueError):
            falla()

        assert contador == 1

    def test_segundos_espera_respetado(self):
        """Verifica que se espere el tiempo configurado entre reintentos."""

        contador = 0

        @reintentar(veces=3, segundos_espera=0.01)
        def falla() -> None:
            nonlocal contador
            contador += 1
            if contador < 3:
                raise ValueError("aún no")

        with patch("app.libreria.reintentos.time.sleep") as mock_sleep:
            falla()
            assert mock_sleep.call_count == 2  # 2 pausas para 3 intentos
