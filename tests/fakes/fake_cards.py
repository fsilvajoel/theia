from dataclasses import dataclass, field
from datetime import datetime

from tehia.modulos.cards.dominio.numbers import CardNumbers
from tehia.modulos.cards.providers.repository import CardRepository
from tehia.shared.ids import UsuarioId


@dataclass
class FakeCards(CardRepository):
    stored: dict[UsuarioId, CardNumbers] = field(default_factory=dict)
    reserved: dict[UsuarioId, datetime] = field(default_factory=dict)

    async def save(self, user_id: UsuarioId, numbers: CardNumbers, now: datetime) -> None:
        self.stored.setdefault(user_id, numbers)

    async def get(self, user_id: UsuarioId) -> CardNumbers | None:
        return self.stored.get(user_id)

    async def reserve_send(self, user_id: UsuarioId, now: datetime) -> bool:
        if user_id not in self.stored or user_id in self.reserved:
            return False
        self.reserved[user_id] = now
        return True

    async def release_send(self, user_id: UsuarioId) -> None:
        self.reserved.pop(user_id, None)
