"""Desafio de leitura de 27/12/2026 a 02/01/2027 com Ana, Léo e Rui, em memória."""

from datetime import date, datetime
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from tests.fakes.challenges import FakeActiveDays, FakeChallengeRepository
from tests.fakes.rooms import FakeRoomRepository

from tehia.modulos.desafios.casos_de_uso.manage import ManageChallenges
from tehia.modulos.desafios.casos_de_uso.participate import JoinStatus, Participation
from tehia.modulos.desafios.dominio.challenge import ChallengeId, Topic
from tehia.modulos.salas.casos_de_uso.rooms import (
    AnswerResult,
    EnterStatus,
    RoomService,
    RoomView,
)
from tehia.modulos.salas.dominio.room import Answer, Mode, RoomId
from tehia.modulos.salas.providers.repository import Membership
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok

ZONE = "America/Sao_Paulo"
FIRST = date(2026, 12, 27)
DAY = date(2026, 12, 28)


def at(hour: int, minute: int = 0, second: int = 0, day: date = DAY) -> datetime:
    """Hora local de São Paulo; sem ``day``, 28/12."""
    return datetime(day.year, day.month, day.day, hour, minute, second, tzinfo=ZoneInfo(ZONE))


class SpyRoomRepository(FakeRoomRepository):
    """Anota a ordem das travas."""

    def __init__(self, challenges: FakeChallengeRepository) -> None:
        super().__init__(challenges)
        self.locks: list[str] = []

    async def lock_user(self, user_id: UsuarioId) -> None:
        self.locks.append("pessoa")

    async def membership(
        self, user_id: UsuarioId, challenge_id: UUID, *, lock: bool = False
    ) -> Membership | None:
        if lock:
            self.locks.append("desafio")
        return await super().membership(user_id, challenge_id, lock=lock)


class Scenario:
    def __init__(self) -> None:
        self.challenges = FakeChallengeRepository()
        # Os dias guardados pelo "Fiz" são a fonte de dia ativo.
        self.active = FakeActiveDays(self.challenges.kept_days)
        self.manage = ManageChallenges(self.challenges, "segredo", self.active)
        self.participation = Participation(self.challenges, "segredo", self.active)
        self.repository = SpyRoomRepository(self.challenges)
        self.service = RoomService(self.repository)

    def person(self, nickname: str) -> UsuarioId:
        user_id = UsuarioId(uuid4())
        self.challenges.add_person(user_id, nickname, ZONE)
        return user_id

    async def setup(self, *, release: bool = True) -> None:
        created = at(8, day=FIRST)
        self.ana = self.person("Ana")
        result = await self.manage.create(self.ana, ZONE, Topic.READING, 7, FIRST, created)
        assert isinstance(result, Ok)
        self.challenge_id: ChallengeId = result.valor.id
        if release:
            code = await self.challenges.release_code(self.challenge_id)
            assert await self.manage.release(code, created) is not None
            self.leo = await self.join("Léo")
            self.rui = await self.join("Rui")

    async def join(self, nickname: str) -> UsuarioId:
        user_id = self.person(nickname)
        await self.rejoin(user_id)
        return user_id

    async def rejoin(self, user_id: UsuarioId, now: datetime | None = None) -> None:
        token = await self.manage.invite(self.ana_or_owner(), self.challenge_id)
        assert token is not None
        status, _ = await self.participation.join(user_id, token, now or at(9, day=FIRST))
        assert status is JoinStatus.JOINED

    def ana_or_owner(self) -> UsuarioId:
        return self.challenges.stored[self.challenge_id].challenge.owner_id

    async def view(self, user_id: UsuarioId, now: datetime) -> RoomView:
        view = await self.service.view(user_id, ZONE, self.challenge_id, now)
        assert view is not None
        return view

    async def enter(
        self, user_id: UsuarioId, now: datetime, mode: Mode = Mode.NEUTRAL
    ) -> tuple[EnterStatus, RoomView]:
        status, view = await self.service.enter(user_id, ZONE, self.challenge_id, mode, now)
        assert view is not None
        return status, view

    async def open(self, user_id: UsuarioId, now: datetime, mode: Mode = Mode.NEUTRAL) -> RoomId:
        _, view = await self.enter(user_id, now, mode)
        assert view.room is not None
        return view.room.id

    async def answer(
        self, user_id: UsuarioId, session_id: RoomId, answer: Answer, now: datetime
    ) -> AnswerResult:
        return await self.service.answer(user_id, ZONE, session_id, answer, now)
