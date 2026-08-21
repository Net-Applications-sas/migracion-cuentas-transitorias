import json
from datetime import datetime
from logging import getLogger

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.libreria.excepciones import ErrorRpa

logger = getLogger(__name__)


class UtilidadesDB:
    def __init__(self, config: ConfiguracionApp, db: PuertoBaseDatos) -> None:
        self._config = config
        self._esquema = config.root.base_datos.esquema
        self._db = db

    def completar_historia_usuario(self, cod_hu: str, id_ticket: int) -> None:
        logger.info("Actualizando estado de la historia de usuario: %s", cod_hu)
        query = f"""UPDATE {self._esquema}.control_hu SET estado = 1 
        WHERE codigo_hu = ? AND id_ticket = ?"""
        cursor = self._db.conectar()

        try:
            cursor.ejecutar(query, (cod_hu, id_ticket))
            cursor.confirmar()
        except Exception as exc:
            msg = f"Error actualizando historia de usuario {cod_hu} id ticket {id_ticket} {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc
        finally:
            cursor.cerrar()

    def obtener_contexto_hu(self, cod_hu: str, id_ticket: int) -> str | None:
        query = f"""SELECT contexto FROM {self._esquema}.control_hu 
        WHERE id_ticket = ? AND codigo_hu = ?"""

        try:
            resultado = self._db.seleccionar(consulta=query, parametros=(id_ticket, cod_hu))
            if not resultado:
                return None

            contexto_hu = next((item for item in resultado[0] if item is not None), None)
            return str(contexto_hu) if contexto_hu is not None else contexto_hu
        except Exception as exc:
            msg = f"Error obteniendo contexto historia de usuario {cod_hu} ticket {id_ticket} {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc

    def actualizar_contexto_hu(self, cod_hu: str, id_ticket: int, nuevo_contexto: dict) -> None:
        contexto_str = json.dumps(nuevo_contexto)
        query = f"""UPDATE {self._esquema}.control_hu SET contexto = ? 
        WHERE codigo_hu = ? AND id_ticket = ?"""
        cursor = self._db.conectar()

        try:
            cursor.ejecutar(consulta=query, parametros=(contexto_str, cod_hu, id_ticket))
            cursor.confirmar()
        except Exception as exc:
            msg = f"Error actualizando contexto historia usuario {cod_hu} ticket {id_ticket} {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc
        finally:
            cursor.cerrar()

    def _consultar_fecha_programacion(self, id_ticket: int) -> datetime:
        query = f"SELECT marca_programacion FROM {self._esquema}.ticket_insumo WHERE id_ticket = ?"

        try:
            resultado = self._db.seleccionar(consulta=query, parametros=(id_ticket,))
            if not resultado:
                raise ValueError("No se encontro fecha programación: ticket=[%s]", id_ticket)

            fecha = resultado[0][0]
            if not isinstance(fecha, datetime):
                raise TypeError(f"Se esperaba datetime, se recibió {type(resultado)}")

            return fecha
        except Exception as exc:
            msg = f"Error al consultar la fecha de programación del reporte en SAP: {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc
