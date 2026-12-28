"""Quem sai deixa o total do grupo igual: nada dela se deduz pela queda."""

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from tests.fakes.challenges import FakeActiveDays, FakeChallengeRepository

from tehia.modulos.desafios.casos_de_uso.manage import ManageChallenges
from tehia.modulos.desafios.casos_de_uso.participate import JoinStatus, Participation
from tehia.modulos.desafios.casos_de_uso.view import ViewChallenges
from tehia.modulos.desafios.dominio.challenge import ChallengeId, Topic
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok

ZONE = "America/Sao_Paulo"
START = datetime(2027, 1, 4, 15, tzinfo=UTC)
DAY_2 = START + timedelta(days=1)
DAY_3 = START + timedelta(days=2)
FIRST = date(2027, 1, 4)
SECOND = date(2027, 1, 5)
THIRD = date(2027, 1, 6)


class Group:
    """Ana (dona), Léo, Rui, Bia e Eva num desafio liberado para dez."""

    def __init__(self) -> None:
        self.repository = FakeChallengeRepository()
        self.active = FakeActiveDays()
        self.ana, self.leo, self.rui, self.bia, self.eva = (UsuarioId(uuid4()) for _ in range(5))
        for user_id, nickname in zip(
            (self.ana, self.leo, self.rui, self.bia, self.eva),
            ("ana", "leo", "rui", "bia", "eva"),
            strict=True,
        ):
            self.repository.add_person(user_id, nickname, ZONE)
        self.manage = ManageChallenges(self.repository, "s", self.active)
        self.participation = Participation(self.repository, "s", self.active)
        self.view = ViewChallenges(self.repository, self.active)
        self.id: ChallengeId
        self.token = ""

    async def start(self) -> None:
        created = await self.manage.create(self.ana, ZONE, Topic.READING, 7, FIRST, START)
        assert isinstance(created, Ok)
        self.id = created.valor.id
        await self.manage.release(await self.repository.release_code(self.id), START)
        token = await self.manage.invite(self.ana, self.id)
        assert token is not None
        self.token = token
        for user_id in (self.leo, self.rui, self.bia):
            await self.join(user_id, START)

    async def join(self, user_id: UsuarioId, now: datetime) -> None:
        status, _ = await self.participation.join(user_id, self.token, now)
        assert status is JoinStatus.JOINED

    async def total(self, now: datetime) -> int | None:
        view = await self.view.details(self.ana, self.id, now)
        assert view is not None
        return view.group_total


@pytest.fixture
async def group() -> Group:
    created = Group()
    await created.start()
    await created.join(created.eva, START)
    return created


async def test_total_survives_leaving_with_private_today(group: Group) -> None:
    group.active.add(group.leo, FIRST, SECOND, THIRD)
    assert await group.total(DAY_3) == 2
    assert await group.participation.leave(group.leo, group.id, DAY_3)
    assert await group.total(DAY_3) == 2


async def test_total_survives_removal_with_marked_today(group: Group) -> None:
    group.active.add(group.leo, FIRST)
    await group.participation.mark(group.leo, ZONE, group.id, THIRD, DAY_3)
    assert await group.total(DAY_3) == 2
    assert await group.manage.remove(group.ana, group.id, "leo", DAY_3)
    assert await group.total(DAY_3) == 2
    view = await group.view.details(group.ana, group.id, DAY_3)
    assert view is not None
    assert view.feed == []
    assert "leo" not in [row.nickname for row in view.board]


async def test_total_counts_late_entry_only_from_joining() -> None:
    group = Group()
    await group.start()
    group.active.add(group.eva, FIRST, SECOND)
    await group.join(group.eva, DAY_2)
    assert await group.total(DAY_3) == 1
    await group.participation.leave(group.eva, group.id, DAY_3)
    assert await group.total(DAY_3) == 1


async def test_total_stays_hidden_below_four_current_members(group: Group) -> None:
    group.active.add(group.leo, FIRST)
    await group.participation.leave(group.leo, group.id, DAY_2)
    assert await group.total(DAY_2) == 1
    await group.participation.leave(group.rui, group.id, DAY_2)
    assert await group.total(DAY_2) is None


async def test_next_round_starts_from_zero(group: Group) -> None:
    group.active.add(group.leo, FIRST)
    await group.participation.leave(group.leo, group.id, DAY_2)
    end = START + timedelta(days=8)
    again = await group.manage.repeat(group.ana, group.id, date(2027, 1, 13), end)
    assert isinstance(again, Ok)
    assert again.valor.departed_days == 0
