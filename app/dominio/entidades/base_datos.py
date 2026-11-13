from dataclasses import dataclass

from pydantic import BaseModel


@dataclass(frozen=True, slots=True)
class ModeloBaseDatos(BaseModel):
    ip: str
    usuario: str
    contrasena: str
    base_datos: str
    esquema: str
    # Variable env: DATABASE__SERVIDOR_CONFIAR_CERTIFICADO.
    # En True (comportamiento actual) desactiva la validación TLS del certificado;
    # en producción debería migrar a False cuando el entorno cuente con certificados válidos.
    servidor_confiar_certificado: bool = True


@dataclass(frozen=True, slots=True)
class ModeloParametrosBD:
    nombre: str
    valor: str
    descripcion: str | None
