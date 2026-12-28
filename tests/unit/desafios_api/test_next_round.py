"""Entrada na rodada seguinte sem link e o "hoje" de quem lê no cartão."""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

from tests.fakes.challenges import FakeActiveDays, FakeChallengeRepository

from tehia.modulos.desafios.casos_de_uso.manage import ManageChallenges
from tehia.modulos.desafios.casos_de_uso.participate import JoinStatus, Participation
from tehia.modulos.desafios.casos_de_uso.view import ViewChallenges
from tehia.modulos.desafios.dominio.challenge import ChallengeId, Topic
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok

SECRET = "s" * 32
NOW = datetime(2026, 12, 27, 15, tzinfo=UTC)
LATER = NOW + timedelta(days=8)


@dataclass
class Rounds:
    repository: FakeChallengeRepository = field(default_factory=FakeChallengeRepository)

    @property
    def manage(self) -> ManageChallenges:
        return ManageChallenges(self.repository, SECRET, FakeActiveDays())

    @property
    def participation(self) -> Participation:
        return Participation(self.repository, SECRET, FakeActiveDays())

    def person(self, nickname: str, timezone: str = "America/Sao_Paulo") -> UsuarioId:
        user_id = UsuarioId(uuid4())
        self.repository.add_person(user_id, nickname, timezone)
        return user_id

    async def create(self, owner: UsuarioId) -> ChallengeId:
        result = await self.manage.create(
            owner, "America/Sao_Paulo", Topic.READING, 7, NOW.date(), NOW
        )
        assert isinstance(result, Ok)
        return result.valor.id

    async def enter(self, user_id: UsuarioId, owner: UsuarioId, challenge: ChallengeId) -> None:
        token = await self.manage.invite(owner, challenge)
        assert token is not None
        status, _ = await self.participation.join(user_id, token, NOW)
        assert status is JoinStatus.JOINED

    async def repeat(self, owner: UsuarioId, challenge: ChallengeId) -> ChallengeId:
        result = await self.manage.repeat(owner, challenge, LATER.date(), LATER)
        assert isinstance(result, Ok)
        return result.valor.id

    async def release(self, challenge: ChallengeId) -> None:
        code = await self.repository.release_code(challenge)
        assert await self.manage.release(code, LATER) is not None


async def _two_rounds(
    *, released: bool = True
) -> tuple[Rounds, UsuarioId, UsuarioId, ChallengeId, ChallengeId]:
    rounds = Rounds()
    ana, leo = rounds.person("ana"), rounds.person("leo")
    first = await rounds.create(ana)
    await rounds.enter(leo, ana, first)
    second = await rounds.repeat(ana, first)
    # A rodada repetida não é o primeiro desafio de quem cria: precisa de liberação.
    if released:
        await rounds.release(second)
    return rounds, ana, leo, first, second


async def test_member_of_finished_challenge_enters_next_round() -> None:
    rounds, _, leo, first, second = await _two_rounds()
    join = rounds.participation.join_next
    assert await join(leo, first, LATER) == (JoinStatus.JOINED, second)
    assert await join(leo, first, LATER) == (JoinStatus.ALREADY_IN, second)


async def test_outsider_and_missing_next_round_are_not_found() -> None:
    rounds, _, leo, first, second = await _two_rounds()
    rui = rounds.person("rui")
    join = rounds.participation.join_next
    assert await join(rui, first, LATER) == (JoinStatus.NOT_FOUND, None)
    assert await join(leo, ChallengeId(uuid4()), LATER) == (JoinStatus.NOT_FOUND, None)
    assert await join(leo, second, LATER) == (JoinStatus.NOT_FOUND, None)


async def test_next_round_respects_release_and_deadline() -> None:
    rounds, _, leo, first, second = await _two_rounds(released=False)
    join = rounds.participation.join_next
    assert await join(leo, first, LATER) == (JoinStatus.WAITING_RELEASE, second)
    await rounds.release(second)
    assert await join(leo, first, LATER + timedelta(days=3)) == (JoinStatus.CLOSED, second)


async def test_next_round_respects_capacity() -> None:
    rounds, _, _, first, second = await _two_rounds()
    others = [rounds.person(f"p{n}") for n in range(10)]
    for other in others:
        await rounds.repository.add_member(first, other, NOW)
    results = [await rounds.participation.join_next(o, first, LATER) for o in others]
    assert [status for status, _ in results] == [JoinStatus.JOINED] * 9 + [JoinStatus.FULL]


async def test_removed_person_cannot_come_back_through_the_previous_round() -> None:
    rounds, ana, leo, first, second = await _two_rounds()
    await rounds.participation.join_next(leo, first, LATER)
    assert await rounds.manage.remove(ana, second, "leo", LATER)
    again = await rounds.participation.join_next(leo, first, LATER)
    assert again == (JoinStatus.NOT_FOUND, None)


async def test_card_today_is_the_day_of_the_reader() -> None:
    rounds = Rounds()
    ana = rounds.person("ana")
    leo = rounds.person("leo", "Pacific/Auckland")
    first = await rounds.create(ana)
    await rounds.enter(leo, ana, first)
    view = ViewChallenges(rounds.repository, FakeActiveDays())
    for user_id, today in ((ana, date(2026, 12, 27)), (leo, date(2026, 12, 28))):
        (card,) = await view.mine(user_id, NOW)
        detail = await view.details(user_id, first, NOW)
        assert detail is not None
        assert card.today == detail.card.today == detail.today == today
