from tehia.shared.ids import UsuarioId
from tehia.shared.portas.daily_goal import DailyGoalPort


class FakeDailyGoals(DailyGoalPort):
    def __init__(self) -> None:
        self.goals: dict[UsuarioId, int] = {}

    async def daily_goal(self, user_id: UsuarioId) -> int | None:
        return self.goals.get(user_id)

    async def set_daily_goal(self, user_id: UsuarioId, goal: int | None) -> None:
        if goal is None:
            self.goals.pop(user_id, None)
        else:
            self.goals[user_id] = goal
