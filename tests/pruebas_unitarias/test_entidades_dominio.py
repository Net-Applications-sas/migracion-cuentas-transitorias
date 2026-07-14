"""Pruebas para entidades del dominio (Correo, ConfigCorreo, ModeloBD)."""

import pytest

from app.dominio.entidades.base_datos import ModeloBaseDatos, ModeloParametrosBD
from app.dominio.entidades.correo import ConfigRemitenteCorreo, Correo


class TestCorreo:
    def test_creacion_valores_minimos(self):
        correo = Correo(asunto="Test", cuerpo="<p>Hola</p>", para=["a@b.com"])
        assert correo.asunto == "Test"
        assert correo.cuerpo == "<p>Hola</p>"
        assert correo.para == ["a@b.com"]
        assert correo.cc is None
        assert correo.adjuntos is None

    def test_creacion_valores_completos(self):
        correo = Correo(
            asunto="Alerta",
            cuerpo="Cuerpo plano",
            para=["a@b.com", "c@d.com"],
            cc=["jefe@b.com"],
            adjuntos=["log.txt"],
        )
        assert len(correo.para) == 2
        assert "c@d.com" in correo.para
        assert correo.cc == ["jefe@b.com"]
        assert correo.adjuntos == ["log.txt"]

    def test_es_inmutable(self):
        correo = Correo(asunto="fijo", cuerpo="x", para=["a@b.com"])
        with pytest.raises(AttributeError):
            correo.asunto = "nuevo"  # type: ignore[misc]

    def test_cc_opcional(self):
        correo_sin_cc = Correo(asunto="s", cuerpo="c", para=["a@b.com"])
        assert correo_sin_cc.cc is None

        correo_con_cc = Correo(asunto="s", cuerpo="c", para=["a@b.com"], cc=["x@y.com"])
        assert correo_con_cc.cc == ["x@y.com"]

    def test_adjuntos_opcional(self):
        correo = Correo(asunto="s", cuerpo="c", para=["a@b.com"])
        assert correo.adjuntos is None


class TestConfigRemitenteCorreo:
    def test_creacion_valores_tipicos(self):
        config = ConfigRemitenteCorreo(
            id_cliente="cli-123",
            id_tenant="ten-456",
            usuario="bot@empresa.com",
            secreto="s3cr3t",
            servidor="mail.empresa.com",
        )
        assert config.id_cliente == "cli-123"
        assert config.id_tenant == "ten-456"
        assert config.usuario == "bot@empresa.com"
        assert config.secreto == "s3cr3t"
        assert config.servidor == "mail.empresa.com"

    def test_es_inmutable(self):
        config = ConfigRemitenteCorreo(
            id_cliente="a",
            id_tenant="b",
            usuario="c",
            secreto="d",
            servidor="e",
        )
        with pytest.raises(AttributeError):
            config.secreto = "otro"


class TestModeloBaseDatos:
    def test_creacion_valores_tipicos(self):
        modelo = ModeloBaseDatos(
            ip="192.168.1.1",
            usuario="admin",
            contrasena="pass",
            base_datos="RPA_DB",
            esquema="mig_cuentas",
        )
        assert modelo.ip == "192.168.1.1"
        assert modelo.usuario == "admin"
        assert modelo.base_datos == "RPA_DB"
        assert modelo.esquema == "mig_cuentas"

    def test_es_inmutable(self):
        modelo = ModeloBaseDatos(
            ip="x", usuario="x", contrasena="x", base_datos="x", esquema="x"
        )
        with pytest.raises(AttributeError):
            modelo.ip = "otra"


class TestModeloParametrosBD:
    def test_creacion(self):
        param = ModeloParametrosBD(
            nombre="MaxIntentos", valor="3", descripcion="Número máximo de reintentos"
        )
        assert param.nombre == "MaxIntentos"
        assert param.valor == "3"
        assert param.descripcion == "Número máximo de reintentos"

    def test_descripcion_opcional(self):
        param = ModeloParametrosBD(nombre="x", valor="y", descripcion=None)
        assert param.descripcion is None
