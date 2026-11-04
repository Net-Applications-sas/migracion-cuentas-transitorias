from datetime import datetime, timedelta

from app.dominio.entidades.contexto import FilaCalendario, ParametrosReporte, TipoReporte
from app.libreria.excepciones import CalendarioIncompletoError

MESES = [
    "ENERO",
    "FEBRERO",
    "MARZO",
    "ABRIL",
    "MAYO",
    "JUNIO",
    "JULIO",
    "AGOSTO",
    "SEPTIEMBRE",
    "OCTUBRE",
    "NOVIEMBRE",
    "DICIEMBRE",
]


def ultimo_dia_mes_anterior(hoy: datetime) -> datetime:
    return hoy.replace(day=1) - timedelta(days=1)


def mes_anterior(hoy: datetime) -> str:
    return MESES[ultimo_dia_mes_anterior(hoy).month - 1]


def es_cierre(hoy: datetime, g: datetime) -> bool:
    """Del día 1 del mes de G hasta G, inclusive (equivale a la consulta de HU01)."""
    return g.replace(day=1) <= hoy <= g


def en_ventana_extemporaneo(hoy: datetime, g: datetime, j: datetime) -> bool:
    """Réplica de HU15: solo compara números de día."""
    return g.day < hoy.day <= j.day + 1


def planificar_dia(hoy: datetime, fila: FilaCalendario | None) -> ParametrosReporte:
    if fila is None or fila.fecha_procesar_bot is None:
        msg = f"Falta 'Fecha procesar BOT' para {mes_anterior(hoy)}: no se puede decidir el cierre"
        raise CalendarioIncompletoError(msg)

    fin_mes = ultimo_dia_mes_anterior(hoy)
    g, j = fila.fecha_procesar_bot, fila.informe_extemporaneo
    cierre = es_cierre(hoy, g)

    if j is None:
        raise CalendarioIncompletoError(f"Falta 'Informe extemporáneo' para {mes_anterior(hoy)}")

    extm = en_ventana_extemporaneo(hoy=hoy, g=g, j=j)
    return ParametrosReporte(
        tipo=TipoReporte.CIERRE if cierre else TipoReporte.BASE,
        fecha_sap=fin_mes if cierre else hoy,
        generar_extemporaneo=extm,
        fecha_sap_extemporaneo=fin_mes if extm else None,
    )
