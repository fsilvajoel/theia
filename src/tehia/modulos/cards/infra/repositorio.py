from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.cards.dominio.numbers import CardNumbers
from tehia.modulos.cards.infra.modelo import CardModel
from tehia.modulos.cards.providers.repository import CardRepository
from tehia.shared.ids import UsuarioId


class SqlCardRepository(CardRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, user_id: UsuarioId, numbers: CardNumbers, now: datetime) -> None:
        await self._session.execute(
            insert(CardModel)
            .values(
                user_id=user_id,
                challenge_day=numbers.challenge_day,
                tasks_done=numbers.tasks_done,
                days_on_goal=numbers.days_on_goal,
                best_streak=numbers.best_streak,
                created_at=now,
            )
            .on_conflict_do_nothing(index_elements=[CardModel.user_id, CardModel.challenge_day])
        )

    async def get(self, user_id: UsuarioId, challenge_day: int) -> CardNumbers | None:
        result = await self._session.execute(
            select(CardModel).where(
                CardModel.user_id == user_id, CardModel.challenge_day == challenge_day
            )
        )
        card = result.scalar_one_or_none()
        if card is None:
            return None
        return CardNumbers(
            challenge_day=card.challenge_day,
            tasks_done=card.tasks_done,
            days_on_goal=card.days_on_goal,
            best_streak=card.best_streak,
        )

    async def get_latest(self, user_id: UsuarioId) -> CardNumbers | None:
        result = await self._session.execute(
            select(CardModel)
            .where(CardModel.user_id == user_id)
            .order_by(CardModel.challenge_day.desc())
            .limit(1)
        )
        card = result.scalar_one_or_none()
        if card is None:
            return None
        return CardNumbers(
            challenge_day=card.challenge_day,
            tasks_done=card.tasks_done,
            days_on_goal=card.days_on_goal,
            best_streak=card.best_streak,
        )

    async def reserve_send(self, user_id: UsuarioId, challenge_day: int, now: datetime) -> bool:
        result = await self._session.execute(
            update(CardModel)
            .where(
                CardModel.user_id == user_id,
                CardModel.challenge_day == challenge_day,
                CardModel.sent_at.is_(None),
            )
            .values(sent_at=now)
            .returning(CardModel.user_id)
        )
        return result.scalar_one_or_none() is not None

    async def release_send(self, user_id: UsuarioId, challenge_day: int) -> None:
        await self._session.execute(
            update(CardModel)
            .where(CardModel.user_id == user_id, CardModel.challenge_day == challenge_day)
            .values(sent_at=None)
        )
