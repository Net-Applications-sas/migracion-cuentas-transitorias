from dataclasses import dataclass


@dataclass(frozen=True)
class Correo:
    asunto: str
    cuerpo: str
    para: list[str]
    cc: list[str] | None = None
    adjuntos: list[str] | None = None


@dataclass(frozen=True)
class ConfigRemitenteCorreo:
    id_cliente: str
    id_tenant: str
    usuario: str  # correo con dominio @colsubsidio
    secreto: str
    servidor: str


@dataclass(frozen=True, slots=True)
class TiposDestinatarios:
    negocio: list[str]
    soporte: list[str]
    copia_negocio: list[str]
