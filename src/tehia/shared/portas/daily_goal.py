"""Meta diária opcional, em pontos. Só a própria pessoa vê."""

from typing import Protocol

from tehia.shared.ids import UsuarioId


class DailyGoalPort(Protocol):
    async def daily_goal(self, user_id: UsuarioId) -> int | None:
        """``None``: a pessoa não escolheu meta."""
        ...

    async def set_daily_goal(self, user_id: UsuarioId, goal: int | None) -> None: ...
