import json
from dataclasses import replace
from datetime import datetime
from logging import getLogger

from app.aplicacion.funciones.utilidades_base_datos import UtilidadesDB
from app.dominio.entidades.contexto import ContextoApp, TipoReporte
from app.dominio.puertos.interfaces.us import HistoriaUsuario
from app.libreria.excepciones import ErrorRpa

logger = getLogger(__name__)


class ReporteExtemporaneoUS05(HistoriaUsuario):
    codigo_hu = "HU05"

    def __init__(self, contexto_app: ContextoApp, hus_reporte: list[HistoriaUsuario]) -> None:
        self._ctx_app, self._hus_reporte = contexto_app, hus_reporte
        self._config = contexto_app.configuracion
        self._utilsdb = UtilidadesDB(config=self._config, db=contexto_app.basedatos)

    def ejecutar(self) -> None:
        """Ejecuta el reporte extemporáneo cuando el calendario lo indica: crea
        (o reutiliza) un ticket tipo EXTEMPORANEO, ejecuta bajo ese ticket las
        HUs de reporte configuradas y, al finalizar, restablece el ticket
        original y completa el ticket extemporáneo.

        Returns:
            None: no retorna ningún valor.

        Raises:
            ValueError: si el contexto de ejecución no está asignado.
            ErrorRpa: si falla la ejecución de las HUs para el reporte extemporáneo.
        """
        ctx = self._ctx_app.ctx_ejecucion
        if ctx is None:
            raise ValueError("El contexto de ejecución no puede ser None al ejecutar")

        parametros_reporte = ctx.parametros_reporte
        if parametros_reporte is None or not parametros_reporte.generar_extemporaneo:
            logger.info("No se requiere generar reporte extemporáneo | id_ticket=%s", ctx.id_ticket)
            return

        ticket_original = ctx.id_ticket
        scontexto = self._utilsdb.obtener_contexto_hu(self.codigo_hu, ticket_original)
        dcontexto: dict = json.loads(scontexto or "{}")

        # 1. Crear nuevo ticket asociado a la ejecución de reporte extemporáneo
        # 1.1 Actualizar el contexto de la historia de usuario hu05 con el nuevo ticket
        # 2. Reemplazar en memoria el ticket nuevo por el ticket anterior
        # 3. Ejecutar las HUs de reporte con el nuevo ticket
        # 4. Restablecer el ticket original y completar el ticket de reporte extemporáneo

        ticket_extemporaneo = self.crear_ticket(dcontexto, parametros_reporte.fecha_extemporaneo)
        # Actualizar el contexto de la historia de usuario hu05 con el nuevo ticket
        dcontexto["ticket_extemporaneo"] = ticket_extemporaneo
        self._utilsdb.actualizar_contexto_hu(self.codigo_hu, ticket_original, dcontexto)
        # [IMPORTANTE!] Se reemplaza el ticket original por ticket reporte extemporáneo en memoria
        self._ctx_app.ctx_ejecucion = replace(ctx, id_ticket=ticket_extemporaneo)
        observaciones = "REPORTE EXTEMPORÁNEO COMPLETADO"
        try:
            for hu in self._hus_reporte:
                logger.info("Ejecutando HU para reporte extemporáneo | codigo=%s", hu.codigo_hu)
                hu.ejecutar()
                self._utilsdb.completar_historia_usuario(hu.codigo_hu, ticket_extemporaneo)
                logger.info("HU completada para reporte extemporáneo | codigo=%s", hu.codigo_hu)
        except Exception as exc:
            msg = f"Error ejecutando HU para reporte extemp | ticket={ctx.id_ticket} | error={exc}"
            logger.exception(msg)
            observaciones = "ERROR GENERANDO REPORTE EXTEMPORÁNEO"
            raise ErrorRpa(msg) from exc
        finally:
            # Finalmente, restablecer el ticket original y completar el ticket reporte extemporáneo
            logger.info("Restableciendo ticket original | ticket=%s", ctx.id_ticket)
            # [IMPORTANTE!] Se restablece el ticket original en memoria para ser compleado
            self._ctx_app.ctx_ejecucion = ctx
            self._utilsdb.completar_ticket(ticket_extemporaneo, observaciones)

    def crear_ticket(self, contexto: dict, fecha: datetime | None = None) -> int:
        """Crea un ticket de reporte extemporáneo, o reutiliza el existente si
        ya fue creado en una ejecución anterior, y configura en él las HUs de reporte.

        Args:
            contexto (dict): contexto JSON de la HU05 con el ticket extemporáneo
                previo (si existe).
            fecha (datetime | None): fecha de referencia del reporte
                extemporáneo para el ticket (por defecto None).

        Returns:
            int: identificador del ticket extemporáneo creado o reutilizado.
        """
        # Validar si existe algún ticket activo para el reporte extemporaneo
        ticket_activo = contexto.get("ticket_extemporaneo", None)
        if ticket_activo is not None:
            logger.info("Ticket de reporte extemporáneo ya existe | id_ticket=%s", ticket_activo)
            return ticket_activo

        # Crear un nuevo ticket de reporte extemporáneo
        ticket_extemporaneo = self._utilsdb.crear_ticket(TipoReporte.EXTEMPORANEO, fecha=fecha)
        logger.info("Ticket de reporte extemporáneo creado| id_ticket=%s", ticket_extemporaneo)
        # Incluir las historias de usuario activas en el nuevo ticket de reporte extemporáneo
        # Obtiene unicamente el código de las hu necesarias para genear el reporte extemporáneo
        historias = [hu.codigo_hu for hu in self._hus_reporte]
        self._utilsdb.configurar_hu_por_ticket(ticket_extemporaneo, historias)
        return ticket_extemporaneo
