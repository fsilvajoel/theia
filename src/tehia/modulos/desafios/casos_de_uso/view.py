"""Lista e detalhe dos desafios de quem participa. Sem commit."""

from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, timedelta
from typing import Final

from tehia.modulos.desafios.casos_de_uso.participate import freeze_goal, to_member
from tehia.modulos.desafios.dominio.board import (
    BoardRow,
    Member,
    current_goal,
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
_MAX_ROUNDS: Final = 52


@dataclass(frozen=True, slots=True)
class ChallengeCard:
    id: ChallengeId
    topic: Topic
    duration: int
    starts_on: date
    owner_nickname: str
    day: int
    """Dia do desafio, de 1 a ``duration``; 0 antes do início."""
    phase: Phase
    marked_today: bool
    today: date
    """Dia local de quem lê."""


@dataclass(frozen=True, slots=True)
class ChallengeSummary(ChallengeCard):
    """Cartão da tela inicial: o grupo e os meus pontos."""

    group_total: int | None
    group_goal: int | None
    points: int


@dataclass(frozen=True, slots=True)
class Turma:
    """O grupo que continua de um desafio para outro. Só dias marcados, nunca tarefa."""

    rounds: int
    board: list[BoardRow]
    """Como o placar: três primeiros e a própria linha; zero só aparece para si."""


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
    turma: Turma | None
    """``None`` na primeira rodada: é o mesmo que o placar."""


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

    async def home(self, user_id: UsuarioId, now: datetime) -> list[ChallengeSummary]:
        """``mine`` com o total do grupo (a mesma regra do detalhe) e os meus pontos.

        Só lê. Chame numa transação ainda sem consultas.
        """
        # Desafio, participantes e dias ativos do mesmo instante: uma saída no meio da leitura
        # não aparece pela metade, o que entregaria os dias de quem saiu. Sem travar ninguém.
        await self._repository.read_snapshot()
        challenges = await self._repository.of_user(user_id)
        if not challenges:
            return []
        challenges.sort(key=lambda c: (c.starts_on, str(c.id)), reverse=True)
        rows = {c.id: await self._repository.members(c.id) for c in challenges}
        # Uma leitura para todos os desafios; a regra do total filtra o período de cada um.
        active = await self._active_days.days_by_user(
            list({row.user_id for members in rows.values() for row in members}),
            min(c.starts_on for c in challenges),
            max(c.last_day for c in challenges),
        )
        summaries: list[ChallengeSummary] = []
        for challenge in challenges:
            me = next((row for row in rows[challenge.id] if row.user_id == user_id), None)
            if me is None:
                continue
            members = [
                to_member(challenge, row, active[row.user_id], now) for row in rows[challenge.id]
            ]
            total, goal = _group(challenge, members)
            summaries.append(
                ChallengeSummary(
                    **asdict(_card(challenge, rows[challenge.id], me, now)),
                    group_total=total,
                    group_goal=goal,
                    points=next(len(m.marked) for m in members if m.user_id == user_id),
                )
            )
        return summaries

    async def details(
        self, user_id: UsuarioId, challenge_id: ChallengeId, now: datetime
    ) -> ChallengeView | None:
        """``None`` para desafio inexistente ou alheio, sem distinção."""
        # A trava faz fila com as saídas: participantes e ``departed_days`` saem coerentes.
        challenge = await self._repository.get(challenge_id, lock=True)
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
        members = [to_member(challenge, row, active[row.user_id], now) for row in rows]
        mine = next(member for member in members if member.user_id == user_id)
        yesterday = mine.today - timedelta(days=1)
        is_owner = challenge.owner_id == user_id
        total, goal = _group(challenge, members)
        release_code = None
        if is_owner and not challenge.released:
            release_code = await self._repository.release_code(challenge_id)
        return ChallengeView(
            card=_card(challenge, rows, me, now),
            is_owner=is_owner,
            points=len(mine.marked),
            can_mark_yesterday=yesterday not in me.marked
            and can_mark(challenge, yesterday, mine.today, mine.joined_on),
            group_total=total,
            group_goal=goal,
            board=leaderboard(members, user_id),
            feed=await self._repository.feed(challenge_id, user_id, FEED_LIMIT),
            member_nicknames=[row.nickname for row in rows] if is_owner else [],
            capacity=challenge.capacity,
            release_code=release_code,
            next_id=challenge.next_id,
            today=mine.today,
            turma=await self._turma(challenge_id, members, user_id),
        )

    async def _turma(
        self, challenge_id: ChallengeId, members: list[Member], user_id: UsuarioId
    ) -> Turma | None:
        """Soma as rodadas anteriores de quem está nesta; quem não está nunca aparece."""
        marked = {member.user_id: set(member.marked) for member in members}
        rounds = 1
        current = challenge_id
        while rounds < _MAX_ROUNDS:
            previous = await self._repository.previous(current)
            if previous is None:
                break
            for row in await self._repository.members(previous.id):
                if row.user_id in marked:
                    marked[row.user_id] |= row.marked
            current = previous.id
            rounds += 1
        if rounds == 1:
            return None
        summed = [replace(m, marked=frozenset(marked[m.user_id])) for m in members]
        return Turma(rounds, leaderboard(summed, user_id))


def _group(challenge: Challenge, members: list[Member]) -> tuple[int | None, int | None]:
    """Total e meta que o grupo pode ver."""
    total = group_total(challenge, members)
    # A meta diz quantas pessoas há: sem total visível, também não sai.
    return total, None if total is None else current_goal(challenge, len(members))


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
        starts_on=challenge.starts_on,
        # Se o dono saiu entre as leituras, vale quem herda: quem entrou primeiro.
        owner_nickname=next(
            (r.nickname for r in rows if r.user_id == challenge.owner_id), rows[0].nickname
        ),
        day=day,
        phase=challenge.phase(today),
        marked_today=mine in me.marked,
        today=mine,
    )
