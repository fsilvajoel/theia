"""Lista e detalhe dos desafios de quem participa. Sem commit."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Final

from tehia.modulos.desafios.dominio.board import BoardRow
from tehia.modulos.desafios.dominio.challenge import ChallengeId, Phase, Topic
from tehia.modulos.desafios.providers.repository import ChallengeRepository, FeedItem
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
        raise NotImplementedError

    async def details(
        self, user_id: UsuarioId, challenge_id: ChallengeId, now: datetime
    ) -> ChallengeView | None:
        """``None`` para desafio inexistente ou alheio, sem distinção."""
        raise NotImplementedError
