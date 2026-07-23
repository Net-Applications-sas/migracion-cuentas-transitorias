from app.dominio.puertos.historias_usuario.us_base import HistoriaUsuario


class ProgramacionReporteSapUS(HistoriaUsuario):
    codigo_hu = "HU02"

    def ejecutar(self) -> None:
        return None
