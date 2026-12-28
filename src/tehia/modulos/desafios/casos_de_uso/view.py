"""Lista e detalhe dos desafios de quem participa. Sem commit."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Final

from tehia.modulos.desafios.casos_de_uso.participate import freeze_goal
from tehia.modulos.desafios.dominio.board import (
    BoardRow,
    Member,
    group_goal,
    group_total,
    leaderboard,
)
from tehia.modulos.desafios.dominio.challenge import (
    Challenge,
    ChallengeId,
    Phase,
    Topic,
    can_mark,
    local_day,
)
from tehia.modulos.desafios.providers.repository import (
    ChallengeRepository,
    FeedItem,
    MemberRow,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.dias_ativos import ActiveDaysPort

FEED_LIMIT: Final = 30


@dataclass(frozen=True, slots=True)
class ChallengeCard:
    id: ChallengeId
    topic: Topic
    duration: int
    owner_nickname: str
    day: int
    """Dia do desafio, de 1 a ``duration``; 0 antes do início."""
    phase: Phase
    marked_today: bool
    today: date
    """Dia local de quem lê."""


@dataclass(frozen=True, slots=True)
class ChallengeView:
    card: ChallengeCard
    is_owner: bool
    points: int
    can_mark_yesterday: bool
    group_total: int | None
    group_goal: int | None
    board: list[BoardRow]
    feed: list[FeedItem]
    member_nicknames: list[str]
    """Preenchido só para o dono."""
    capacity: int
    release_code: str | None
    """Só para o dono com liberação pendente."""
    next_id: ChallengeId | None
    today: date
    """Dia local de quem lê, pelo fuso da ``MemberRow`` da pessoa."""


class ViewChallenges:
    def __init__(self, repository: ChallengeRepository, active_days: ActiveDaysPort) -> None:
        self._repository = repository
        self._active_days = active_days

    async def mine(self, user_id: UsuarioId, now: datetime) -> list[ChallengeCard]:
        """Desafios em que a pessoa participa."""
        challenges = await self._repository.of_user(user_id)
        challenges.sort(key=lambda c: (c.starts_on, str(c.id)), reverse=True)
        cards: list[ChallengeCard] = []
        for challenge in challenges:
            members = await self._repository.members(challenge.id)
            me = next((m for m in members if m.user_id == user_id), None)
            if me is not None:
                cards.append(_card(challenge, members, me, now))
        return cards

    async def details(
        self, user_id: UsuarioId, challenge_id: ChallengeId, now: datetime
    ) -> ChallengeView | None:
        """``None`` para desafio inexistente ou alheio, sem distinção."""
        challenge = await self._repository.get(challenge_id)
        if challenge is None:
            return None
        rows = await self._repository.members(challenge_id)
        me = next((row for row in rows if row.user_id == user_id), None)
        if me is None:
            return None
        challenge = await freeze_goal(self._repository, challenge, now)
        active = await self._active_days.days_by_user(
            [row.user_id for row in rows], challenge.starts_on, challenge.last_day
        )
        members = [_member(challenge, row, active[row.user_id], now) for row in rows]
        mine = next(member for member in members if member.user_id == user_id)
        yesterday = mine.today - timedelta(days=1)
        is_owner = challenge.owner_id == user_id
        goal = challenge.goal
        if goal is None:
            goal = group_goal(len(members), challenge.duration)
        release_code = None
        if is_owner and not challenge.released:
            release_code = await self._repository.release_code(challenge_id)
        return ChallengeView(
            card=_card(challenge, rows, me, now),
            is_owner=is_owner,
            points=len(mine.marked),
            can_mark_yesterday=yesterday not in me.marked
            and can_mark(challenge, yesterday, mine.today, mine.joined_on),
            group_total=group_total(challenge, members),
            group_goal=goal,
            board=leaderboard(members, user_id),
            feed=await self._repository.feed(challenge_id, user_id, FEED_LIMIT),
            member_nicknames=[row.nickname for row in rows] if is_owner else [],
            capacity=challenge.capacity,
            release_code=release_code,
            next_id=challenge.next_id,
            today=mine.today,
        )


def _member(challenge: Challenge, row: MemberRow, active: frozenset[date], now: datetime) -> Member:
    """``marked`` sai só com os dias do período desde a entrada, para o placar."""
    joined_on = local_day(row.joined_at, row.timezone)
    first = max(challenge.starts_on, joined_on)
    return Member(
        user_id=row.user_id,
        nickname=row.nickname,
        joined_on=joined_on,
        today=local_day(now, row.timezone),
        marked=frozenset(day for day in row.marked if first <= day <= challenge.last_day),
        active=active,
    )


def _card(
    challenge: Challenge, rows: list[MemberRow], me: MemberRow, now: datetime
) -> ChallengeCard:
    today = local_day(now, challenge.timezone)
    mine = local_day(now, me.timezone)
    day = 0
    if challenge.released and today >= challenge.starts_on:
        day = min((today - challenge.starts_on).days + 1, challenge.duration)
    return ChallengeCard(
        id=challenge.id,
        topic=challenge.topic,
        duration=challenge.duration,
        owner_nickname=next(r.nickname for r in rows if r.user_id == challenge.owner_id),
        day=day,
        phase=challenge.phase(today),
        marked_today=mine in me.marked,
        today=mine,
    )
