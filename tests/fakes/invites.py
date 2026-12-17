"""Repositório de convites em memória."""

from datetime import datetime

from tehia.modulos.cutucada.providers.repository import InviteRepository
from tehia.shared.ids import UsuarioId


class FakeInviteRepository(InviteRepository):
    def __init__(self) -> None:
        self.codes: dict[str, UsuarioId] = {}
        self.entries: dict[UsuarioId, UsuarioId] = {}

    async def find_code(self, user_id: UsuarioId) -> str | None:
        return next((code for code, owner in self.codes.items() if owner == user_id), None)

    async def save_code(self, user_id: UsuarioId, code: str, now: datetime) -> bool:
        if code in self.codes or user_id in self.codes.values():
            return False
        self.codes[code] = user_id
        return True

    async def find_owner(self, code: str) -> UsuarioId | None:
        return self.codes.get(code)

    async def record_entry(
        self, invited_id: UsuarioId, inviter_id: UsuarioId, now: datetime
    ) -> bool:
        if invited_id in self.entries:
            return False
        self.entries[invited_id] = inviter_id
        return True
