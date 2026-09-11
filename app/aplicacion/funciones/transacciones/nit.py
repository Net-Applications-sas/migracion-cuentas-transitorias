from typing_extensions import override

from app.dominio.puertos.interfaces.transaccion import Transaccion


class TransaccionNIT(Transaccion):
    def __init__(self) -> None:
        super().__init__()

    @override
    def ejecutar(self) -> None: ...
