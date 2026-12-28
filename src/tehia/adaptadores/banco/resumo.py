"""Preferência do resumo do fim do dia em ``usuarios.resumo_noturno``."""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.resumo import SummaryPreferencePort

_READ = text("SELECT resumo_noturno FROM usuarios WHERE id = :user")
_WRITE = text("UPDATE usuarios SET resumo_noturno = :enabled WHERE id = :user")


class SqlSummaryPreference(SummaryPreferencePort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def summary_enabled(self, user_id: UsuarioId) -> bool:
        found = await self._session.execute(_READ, {"user": user_id})
        return bool(found.scalar_one_or_none())

    async def set_summary(self, user_id: UsuarioId, on: bool) -> None:
        await self._session.execute(_WRITE, {"user": user_id, "enabled": on})
