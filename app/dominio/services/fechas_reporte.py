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


def es_ultimo_dia_mes(fecha: datetime) -> bool:
    """Determina si la fecha indicada es el último día del mes.

    Args:
        fecha (datetime): fecha a evaluar.

    Returns:
        bool: True si `fecha` es el último día del mes, False en caso contrario.
    """
    primero = (fecha.replace(day=1) + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    return fecha.date() == primero.date()


def mes_actual(hoy: datetime) -> str:
    """Obtiene el nombre del mes actual según la fecha indicada."""
    return MESES[hoy.month - 1]


def ultimo_dia_mes_anterior(hoy: datetime) -> datetime:
    """Calcula el último día del mes anterior a la fecha indicada.

    Args:
        hoy (datetime): fecha de referencia.

    Returns:
        datetime: fecha del último día del mes anterior.
    """
    return hoy.replace(day=1) - timedelta(days=1)


def mes_anterior(hoy: datetime) -> str:
    """Obtiene el nombre del mes anterior a la fecha indicada.

    Args:
        hoy (datetime): fecha de referencia.

    Returns:
        str: nombre del mes anterior en mayúsculas (ej. "OCTUBRE").
    """
    return MESES[ultimo_dia_mes_anterior(hoy).month - 1]


def es_cierre(hoy: datetime, g: datetime) -> bool:
    """Determina si la fecha actual está dentro del periodo de cierre,
    del día 1 del mes de G hasta G, inclusive (equivale a la consulta de HU01).

    Args:
        hoy (datetime): fecha actual a evaluar.
        g (datetime): fecha de procesamiento del bot (cierre del mes).

    Returns:
        bool: True si `hoy` está dentro de la ventana de cierre, False en
        caso contrario.
    """
    return g.replace(day=1) <= hoy <= g


def en_ventana_extemporaneo(hoy: datetime, g: datetime, j: datetime) -> bool:
    """Determina si la fecha actual está dentro de la ventana del reporte
    extemporáneo, comparando solo los números de día (réplica de HU15).

    Args:
        hoy (datetime): fecha actual a evaluar.
        g (datetime): fecha de procesamiento del bot (inicio de la ventana).
        j (datetime): fecha del informe extemporáneo (fin de la ventana).

    Returns:
        bool: True si `hoy` está dentro de la ventana extemporánea, False en
        caso contrario.
    """
    return g.day < hoy.day <= j.day + 1


def planificar_dia(hoy: datetime, fila: FilaCalendario | None) -> ParametrosReporte:
    """Planifica el tipo de reporte y fechas del día según el calendario de cierre.

    Args:
        hoy (datetime): fecha actual de ejecución del bot.
        fila (FilaCalendario | None): fila del calendario de cierre del mes
            anterior; None si no hay datos.

    Returns:
        ParametrosReporte: parámetros del reporte del día (tipo CIERRE o BASE,
        fecha a procesar y ventana extemporánea).

    Raises:
        CalendarioIncompletoError: si falta la fecha de procesamiento del bot
            o la fecha del informe extemporáneo en el calendario.
    """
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
        fecha=fin_mes if cierre else hoy,
        generar_extemporaneo=extm,
        fecha_extemporaneo=fin_mes if extm else None,
    )
