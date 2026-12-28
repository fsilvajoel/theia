"""Meta diária em ``usuarios.meta_diaria``."""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.daily_goal import DailyGoalPort

_READ = text("SELECT meta_diaria FROM usuarios WHERE id = :user")
_WRITE = text("UPDATE usuarios SET meta_diaria = :goal WHERE id = :user")


class SqlDailyGoal(DailyGoalPort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def daily_goal(self, user_id: UsuarioId) -> int | None:
        found = await self._session.execute(_READ, {"user": user_id})
        goal: int | None = found.scalar_one_or_none()
        return goal

    async def set_daily_goal(self, user_id: UsuarioId, goal: int | None) -> None:
        await self._session.execute(_WRITE, {"user": user_id, "goal": goal})
