"""Casos de uso do convite: código de quem convida e atribuição de quem entra."""

from datetime import datetime
from typing import Final

from tehia.modulos.cutucada.dominio.code import ChooseChar, generate_code, is_valid_code
from tehia.modulos.cutucada.providers.repository import InviteRepository
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.invites import InvitesPort

_MAX_ATTEMPTS: Final = 5


class InviteService(InvitesPort):
    def __init__(self, repository: InviteRepository, choose: ChooseChar | None = None) -> None:
        self._repository = repository
        self._choose = choose

    def _new_code(self) -> str:
        return generate_code() if self._choose is None else generate_code(self._choose)

    async def get_or_create_code(self, user_id: UsuarioId, now: datetime) -> str:
        """Um código por pessoa; colisão (rara) gera outro."""
        for _ in range(_MAX_ATTEMPTS):
            existing = await self._repository.find_code(user_id)
            if existing is not None:
                return existing
            code = self._new_code()
            if await self._repository.save_code(user_id, code, now):
                return code
        raise RuntimeError("cutucada.code_collision")

    async def record_entry(self, invited_id: UsuarioId, code: str, now: datetime) -> bool:
        """Código desconhecido ou do próprio convidado não gera atribuição."""
        normalized = code.strip().upper()
        if not is_valid_code(normalized):
            return False
        inviter_id = await self._repository.find_owner(normalized)
        if inviter_id is None or inviter_id == invited_id:
            return False
        return await self._repository.record_entry(invited_id, inviter_id, now)
