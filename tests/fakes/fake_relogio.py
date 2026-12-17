from datetime import datetime

from tehia.shared.portas.relogio import RelogioPort


class FakeRelogio(RelogioPort):
    def __init__(self, agora: datetime) -> None:
        self._agora = agora

    def agora(self) -> datetime:
        return self._agora

    def definir(self, agora: datetime) -> None:
        self._agora = agora
