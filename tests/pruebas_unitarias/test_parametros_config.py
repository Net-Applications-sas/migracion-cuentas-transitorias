"""Pruebas para ValidadorParametro y CargadorConfigBaseDatos."""

from unittest.mock import MagicMock, create_autospec

import pytest

from app.aplicacion.funciones.parametros_config import (
    CargadorConfigBaseDatos,
    TipoDato,
    ValidadorParametro,
)
from app.dominio.puertos.base_datos import PuertoBaseDatos

# ===========================================================================
# ValidadorParametro
# ===========================================================================

TIPO_STRING = "STRING"
TIPO_INT = "INT"
TIPO_BOOL = "BOOLEAN"
TIPO_LISTA = "LIST"


class TestValidadorParametro:
    def test_string_devuelve_texto(self):
        assert ValidadorParametro.validar(TIPO_STRING, "hola") == "hola"

    def test_string_devuelve_vacio(self):
        assert ValidadorParametro.validar(TIPO_STRING, "") == ""

    @pytest.mark.parametrize(
        ("entrada", "esperado"),
        [
            ("42", 42),
            ("0", 0),
            ("-1", -1),
            ("999", 999),
        ],
    )
    def test_int_valido(self, entrada: str, esperado: int):
        assert ValidadorParametro.validar(TIPO_INT, entrada) == esperado

    @pytest.mark.parametrize("entrada", ["abc", "12.5", "", "   "])
    def test_int_invalido_devuelve_texto(self, entrada: str):
        resultado = ValidadorParametro.validar(TIPO_INT, entrada)
        assert isinstance(resultado, str)

    @pytest.mark.parametrize(
        "entrada",
        ["true", "True", "TRUE", "1", "si", "sí", "Sí", "SI", "yes", "YES"],
    )
    def test_boolean_devuelve_true(self, entrada: str):
        assert ValidadorParametro.validar(TIPO_BOOL, entrada) is True

    @pytest.mark.parametrize(
        "entrada",
        ["false", "False", "FALSE", "0", "no", "NO"],
    )
    def test_boolean_devuelve_false(self, entrada: str):
        assert ValidadorParametro.validar(TIPO_BOOL, entrada) is False

    @pytest.mark.parametrize("entrada", ["tal vez", "2", "siempre"])
    def test_boolean_invalido_devuelve_texto(self, entrada: str):
        resultado = ValidadorParametro.validar(TIPO_BOOL, entrada)
        assert isinstance(resultado, str)

    def test_lista_con_pipes(self):
        resultado = ValidadorParametro.validar(TIPO_LISTA, "a|b|c")
        assert resultado == ["a", "b", "c"]

    def test_lista_con_espacios(self):
        resultado = ValidadorParametro.validar(TIPO_LISTA, " uno | dos | tres ")
        assert resultado == ["uno", "dos", "tres"]

    def test_lista_un_elemento(self):
        resultado = ValidadorParametro.validar(TIPO_LISTA, "solo")
        assert resultado == ["solo"]

    def test_lista_vacia_devuelve_lista_con_vacio(self):
        resultado = ValidadorParametro.validar(TIPO_LISTA, "")
        assert resultado == [""]

    def test_tipo_desconocido_falla_a_string(self):
        resultado = ValidadorParametro.validar("FECHA", "2024-01-01")
        assert isinstance(resultado, str)
        assert resultado == "2024-01-01"

    def test_tipo_dato_enum(self):
        assert TipoDato.STRING.value == "STRING"
        assert TipoDato.INT.value == "INT"
        assert TipoDato.BOOLEAN.value == "BOOLEAN"
        assert TipoDato.LIST.value == "LIST"


# ===========================================================================
# CargadorConfigBaseDatos
# ===========================================================================


class TestCargadorConfigBaseDatos:
    @pytest.fixture
    def mock_configuracion(self) -> MagicMock:
        config = MagicMock()
        config.base_datos = MagicMock()
        config.base_datos.esquema = "mig_cuentas_transitorias"
        return config

    @pytest.fixture
    def mock_bd(self) -> MagicMock:
        return create_autospec(PuertoBaseDatos, instance=True)

    @pytest.fixture
    def cargador(
        self,
        mock_configuracion: MagicMock,
        mock_bd: MagicMock,
    ) -> CargadorConfigBaseDatos:
        return CargadorConfigBaseDatos(
            configuracion=mock_configuracion,
            base_datos=mock_bd,
        )

    def test_obtener_correos_notificacion_retorna_lista(
        self,
        cargador: CargadorConfigBaseDatos,
        mock_bd: MagicMock,
    ) -> None:
        mock_bd.seleccionar.return_value = [
            ("correo1@test.com",),
            ("correo2@test.com",),
        ]

        correos = cargador.obtener_correos_notificacion()

        assert correos == ["correo1@test.com", "correo2@test.com"]
        mock_bd.seleccionar.assert_called_once()

    def test_obtener_correos_sin_resultados_lanza_error(
        self,
        cargador: CargadorConfigBaseDatos,
        mock_bd: MagicMock,
    ) -> None:
        mock_bd.seleccionar.return_value = []

        with pytest.raises(ValueError, match="correos"):
            cargador.obtener_correos_notificacion()

    def test_obtener_config_bd_retorna_diccionario(
        self,
        cargador: CargadorConfigBaseDatos,
        mock_bd: MagicMock,
    ) -> None:
        mock_bd.seleccionar.return_value = [
            ("NombreProceso", "Migracion RPA", "STRING"),
            ("MaxIntentos", "3", "INT"),
            ("ModoDebug", "true", "BOOLEAN"),
            ("Destinos", "a|b|c", "LIST"),
        ]

        config = cargador.obtener_config_bd()

        assert config["NombreProceso"] == "Migracion RPA"
        assert config["MaxIntentos"] == 3
        assert config["ModoDebug"] is True
        assert config["Destinos"] == ["a", "b", "c"]
        mock_bd.seleccionar.assert_called_once()

    def test_obtener_config_bd_sin_resultados_lanza_error(
        self,
        cargador: CargadorConfigBaseDatos,
        mock_bd: MagicMock,
    ) -> None:
        mock_bd.seleccionar.return_value = []

        with pytest.raises(ValueError, match="parámetros"):
            cargador.obtener_config_bd()
