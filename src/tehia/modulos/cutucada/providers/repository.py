from datetime import datetime
from typing import Protocol

from tehia.shared.ids import UsuarioId


class InviteRepository(Protocol):
    async def find_code(self, user_id: UsuarioId) -> str | None: ...

    async def save_code(self, user_id: UsuarioId, code: str, now: datetime) -> bool:
        """Grava o código; ``False`` se o código ou o usuário já tiver linha."""
        ...

    async def find_owner(self, code: str) -> UsuarioId | None: ...

    async def record_entry(
        self, invited_id: UsuarioId, inviter_id: UsuarioId, now: datetime
    ) -> bool:
        """Grava a atribuição; ``False`` se o convidado já tiver uma (a primeira vale)."""
        ...
