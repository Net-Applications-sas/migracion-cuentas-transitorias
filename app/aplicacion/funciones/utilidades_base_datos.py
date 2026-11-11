import json
from datetime import datetime
from logging import getLogger

from app.dominio.configuracion import ConfiguracionApp
from app.dominio.entidades.contexto import TipoReporte
from app.dominio.puertos.base_datos import PuertoBaseDatos
from app.libreria.excepciones import ErrorRpa

logger = getLogger(__name__)


class UtilidadesDB:
    def __init__(self, config: ConfiguracionApp, db: PuertoBaseDatos) -> None:
        self._config = config
        self._esquema = config.root.base_datos.esquema
        self._db = db

    def actualizar_ticket(self, id_ticket: int, observaciones: str, estado: int = 0) -> None:
        logger.info("Actualizando estado del ticket: %d", id_ticket)
        query = f"UPDATE {self._esquema}.ticket_insumo SET observaciones = ? WHERE id_ticket = ?"

        # Validar si el estado es compleado (1) y si hay historias de usuario pendientes
        # Si el estado es para terminar el ticket entonces se sobreescribe el query
        if estado:
            # Validar si las historias de usuario asociadas al ticket están completas
            remanetes = self._validar_historias(id_ticket)
            if remanetes:
                msg = "No se puede completar ticket %d. Hay historias de usuario pendientes: %d"
                logger.warning(msg, id_ticket, remanetes)
                raise ErrorRpa("Historias de usuario pependientes para el ticket %d", id_ticket)

            query = f"""
            UPDATE {self._esquema}.ticket_insumo 
            SET estado = 1, observaciones = ? WHERE id_ticket = ?
            """

        cursor = self._db.conectar()
        try:
            cursor.ejecutar(query, (observaciones, id_ticket))
            cursor.confirmar()
        except Exception as exc:
            msg = f"Error actualizando estado del ticket {id_ticket}: {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc
        finally:
            cursor.cerrar()

    def actualizar_fecha_reporte(self, id_ticket: int, fecha_reporte: datetime) -> None:
        """Persiste la fecha del reporte (PA_STIDA) calculada por el calendario,
        para que la programación del job en SAP use la fecha correcta y no la de
        creación del ticket."""
        logger.info("Actualizando fecha de reporte del ticket %d", id_ticket)
        query = f"UPDATE {self._esquema}.ticket_insumo SET fecha_reporte = ? WHERE id_ticket = ?"

        cursor = self._db.conectar()
        try:
            cursor.ejecutar(query, (fecha_reporte, id_ticket))
            cursor.confirmar()
        except Exception as exc:
            msg = f"Error actualizando la fecha de reporte del ticket {id_ticket}: {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc
        finally:
            cursor.cerrar()

    def _validar_historias(self, id_ticket: int) -> int:
        query = f"""
        SELECT CASE 
        WHEN EXISTS(
            SELECT 1
            FROM {self._esquema}.ticket_insumo ti
            INNER JOIN {self._esquema}.control_hu ch 
            ON
            ti.id_ticket = ch.id_ticket
            WHERE ti.id_ticket = {id_ticket}
            AND ch.estado = 0
        )
        THEN 1
        ELSE 0
        END AS hu_remanentes;
        """
        try:
            resultado = self._db.seleccionar(consulta=query)
            if not resultado:
                raise ValueError(f"No se encontraron resultados para el ticket {id_ticket}")

            assert isinstance(resultado[0][0], int)
            hu_remanentes = resultado[0][0]
            return hu_remanentes
        except Exception as exc:
            msg = "Error intentando validar HU para el ticket %s"
            raise ErrorRpa(msg % id_ticket) from exc

    def crear_ticket(
        self, tipo_ticket: TipoReporte = TipoReporte.BASE, fecha: datetime | None = None
    ) -> int:
        import socket

        nombre_maquina: str = socket.gethostname()
        if fecha is None:
            fecha = datetime.now()

        query = f"""
        INSERT INTO {self._esquema}.ticket_insumo (maquina, fecha_reporte, tipo_reporte)
        OUTPUT INSERTED.id_ticket VALUES (?, ?, ?)
        """
        cursor = self._db.conectar()

        try:
            logger.info("Creando un nuevo ticket de insumo")
            cursor.ejecutar(consulta=query, parametros=(nombre_maquina, fecha, tipo_ticket))
            id_ticket = cursor.obtener_una()
            cursor.confirmar()

            if not id_ticket or not isinstance(id_ticket, int):
                raise ValueError("Error creando nuevo ticket insumo, Id no obtenido correctamente")

            return id_ticket
        except Exception as exc:
            logger.exception("Error creando un nuevo ticket de insumo %s", exc)
            raise ErrorRpa("Error realizando la creación de ticket de insumo %s", str(exc)) from exc
        finally:
            cursor.cerrar()

    def configurar_hu_por_ticket(self, id_ticket: int, historias: list[str]) -> None:
        logger.info("Configurando historias de usuario para el ticket %s", id_ticket)
        query = f"INSERT INTO {self._esquema}.control_hu (codigo_hu, id_ticket) VALUES (?, ?)"
        parametros = [(historia, id_ticket) for historia in historias]
        cursor = self._db.conectar()

        try:
            cursor.ejecutar_muchos(consulta=query, parametros=parametros)
            cursor.confirmar()
        except Exception as exc:
            msg = "Error configurando historias usuario %s %s"
            logger.exception(msg, id_ticket, exc)
            raise ErrorRpa(msg) from exc
        finally:
            cursor.cerrar()

    def completar_ticket(self, id_ticket: int, observaciones: str = "TICKET COMPLETADO") -> None:
        query = f"""
        UPDATE {self._esquema}.ticket_insumo
        SET
        estado = 1, observaciones = ?
        WHERE id_ticket = ?
        """
        cursor = self._db.conectar()

        try:
            cursor.ejecutar(query, (observaciones, id_ticket))
            cursor.confirmar()
        except Exception as exc:
            msg = f"Error completando ticket {id_ticket} {exc}"
            logger.exception(msg)
            raise ErrorRpa(msg) from exc
        finally:
            cursor.cerrar()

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
