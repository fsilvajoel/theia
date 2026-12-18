from dataclasses import dataclass, field
from datetime import datetime

from tehia.modulos.cards.dominio.numbers import CardNumbers
from tehia.modulos.cards.providers.repository import CardRepository
from tehia.shared.ids import UsuarioId


@dataclass
class FakeCards(CardRepository):
    stored: dict[tuple[UsuarioId, int], CardNumbers] = field(default_factory=dict)
    reserved: dict[tuple[UsuarioId, int], datetime] = field(default_factory=dict)

    async def save(self, user_id: UsuarioId, numbers: CardNumbers, now: datetime) -> None:
        self.stored.setdefault((user_id, numbers.challenge_day), numbers)

    async def get(self, user_id: UsuarioId, challenge_day: int) -> CardNumbers | None:
        return self.stored.get((user_id, challenge_day))

    async def get_latest(self, user_id: UsuarioId) -> CardNumbers | None:
        cards = [c for (u, _), c in self.stored.items() if u == user_id]
        if not cards:
            return None
        return max(cards, key=lambda c: c.challenge_day)

    async def reserve_send(self, user_id: UsuarioId, challenge_day: int, now: datetime) -> bool:
        key = (user_id, challenge_day)
        if key not in self.stored or key in self.reserved:
            return False
        self.reserved[key] = now
        return True

    async def release_send(self, user_id: UsuarioId, challenge_day: int) -> None:
        self.reserved.pop((user_id, challenge_day), None)
