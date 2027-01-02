"""Preferência do resumo do fim do dia em ``usuarios``."""

from datetime import datetime, time

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.resumo import (
    DEFAULT_SUMMARY_TIME,
    SummaryChoice,
    SummaryPreferencePort,
)

_READ = text("SELECT resumo_noturno FROM usuarios WHERE id = :user")
_WRITE = text("UPDATE usuarios SET resumo_noturno = :enabled WHERE id = :user")
_CHOICE = text(
    "SELECT resumo_noturno, resumo_horario, resumo_perguntado_em FROM usuarios WHERE id = :user"
)
_SET_TIME = text("UPDATE usuarios SET resumo_horario = :at WHERE id = :user")
# Um UPDATE só: dois canais ao mesmo tempo não perguntam duas vezes.
_CLAIM = text(
    "UPDATE usuarios SET resumo_perguntado_em = :now WHERE id = :user AND resumo_noturno "
    "AND resumo_horario IS NULL AND resumo_perguntado_em IS NULL RETURNING id"
)


class SqlSummaryPreference(SummaryPreferencePort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def summary_enabled(self, user_id: UsuarioId) -> bool:
        found = await self._session.execute(_READ, {"user": user_id})
        return bool(found.scalar_one_or_none())

    async def set_summary(self, user_id: UsuarioId, on: bool) -> None:
        await self._session.execute(_WRITE, {"user": user_id, "enabled": on})

    async def choice(self, user_id: UsuarioId) -> SummaryChoice:
        row = (await self._session.execute(_CHOICE, {"user": user_id})).one()
        on, at, asked_at = row.resumo_noturno, row.resumo_horario, row.resumo_perguntado_em
        return SummaryChoice(
            on=bool(on),
            at=DEFAULT_SUMMARY_TIME if at is None else at,
            asked=asked_at is not None or at is not None or not on,
        )

    async def set_time(self, user_id: UsuarioId, at: time) -> None:
        await self._session.execute(_SET_TIME, {"user": user_id, "at": at})

    async def claim_question(self, user_id: UsuarioId, now: datetime) -> bool:
        found = await self._session.execute(_CLAIM, {"user": user_id, "now": now})
        return found.scalar_one_or_none() is not None
