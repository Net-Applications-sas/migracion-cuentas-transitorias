import logging

from win32com.client import CDispatch

from app.dominio.entidades.sap import SesionSap
from app.dominio.puertos.sap import SapInteraccionesPuerto
from app.libreria.excepciones import ErrorElementoSapNoEncontrado

logger = logging.getLogger(__name__)


class SapInteraccionesAdaptador(SapInteraccionesPuerto):
    def __init__(self, sesion: SesionSap) -> None:
        self._sesion: CDispatch = sesion.sesion_com

    def iniciar_transaccion(self, codigo: str) -> None:
        self._sesion.StartTransaction(codigo)

    def llenar_campo(self, id_campo: str, valor: str) -> None:
        try:
            self._sesion.findById(id_campo).text = valor
        except Exception as e:
            raise ErrorElementoSapNoEncontrado(id_campo) from e

    def clic(self, id_elemento: str) -> None:
        try:
            self._sesion.findById(id_elemento).press()
        except Exception as e:
            raise ErrorElementoSapNoEncontrado(id_elemento) from e

    def obtener_campo(self, id_campo: str) -> str: ...

    def seleccionar_tab(self, id_tab: str) -> None: ...

    def simular_key(self, vkey: int) -> None: ...

    def obtener_texto_barra_estado(self) -> str: ...
