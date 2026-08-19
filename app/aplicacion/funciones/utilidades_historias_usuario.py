from logging import getLogger

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.libreria.excepciones import ErrorRpa

logger = getLogger(__name__)


class UtilidadesHU:
    def __init__(self, config: ConfiguracionApp, db: PuertoBaseDatos) -> None:
        self._config = config
        self._esquema = config.root.base_datos.esquema
        self._db = db

    def completar_historia_usuario(self, cod_hu: str, id_ticket: int) -> None:
        logger.info("Actualizando estado de la historia de usuario: %s", cod_hu)
        query = f"""UPDATE {self._esquema}.control_hu SET estado = 1 
        WHERE codigo_hu = ? AND id_ticket = ?"""

        try:
            cursor = self._db.conectar()
            cursor.ejecutar(query, (cod_hu, id_ticket))
            cursor.confirmar()
        except Exception as exc:
            msg = f"Error actualizando historia de usuario {cod_hu} id ticket {id_ticket} {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc

    def obtener_contexto_hu(self, cod_hu: str, id_ticket: int) -> dict:
        raise NotImplementedError

    def actualizar_contexto_hu(self, cod_hu: str, id_ticket: int, nuevo_contexto: dict) -> None:
        raise NotImplementedError
