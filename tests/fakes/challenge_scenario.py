"""Cenário dos casos de uso de desafio sobre os repositórios em memória."""

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

from tehia.modulos.desafios.casos_de_uso.manage import ManageChallenges
from tehia.modulos.desafios.casos_de_uso.participate import JoinStatus, Participation
from tehia.modulos.desafios.casos_de_uso.view import ChallengeView, ViewChallenges
from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId, Topic
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok
from tests.fakes.challenges import FakeActiveDays, FakeChallengeRepository

ZONE = "America/Sao_Paulo"
FIRST = date(2027, 1, 10)
NOW = datetime(2027, 1, 10, 12, tzinfo=UTC)


def at_day(number: int) -> datetime:
    """Meio-dia UTC do dia ``number`` de um desafio que começa em ``FIRST``."""
    return NOW + timedelta(days=number - 1)


class Scenario:
    def __init__(self) -> None:
        self.repository = FakeChallengeRepository()
        self.active = FakeActiveDays()
        self.manage = ManageChallenges(self.repository, "segredo", self.active)
        self.participation = Participation(self.repository, "segredo", self.active)
        self.view = ViewChallenges(self.repository, self.active)

    def person(self, nickname: str, timezone: str = ZONE) -> UsuarioId:
        user_id = UsuarioId(uuid4())
        self.repository.add_person(user_id, nickname, timezone)
        return user_id

    async def create(
        self, owner: UsuarioId, starts_on: date = FIRST, now: datetime = NOW
    ) -> Challenge:
        result = await self.manage.create(owner, ZONE, Topic.STUDY, 7, starts_on, now)
        assert isinstance(result, Ok)
        return result.valor

    async def token(self, challenge_id: ChallengeId) -> str:
        """Token atual do convite, pedido por quem é dono agora."""
        token = await self.manage.invite((await self.stored(challenge_id)).owner_id, challenge_id)
        assert token is not None
        return token

    async def join(
        self, user_id: UsuarioId, challenge_id: ChallengeId, now: datetime = NOW
    ) -> JoinStatus:
        status, _ = await self.participation.join(user_id, await self.token(challenge_id), now)
        return status

    async def enter(
        self,
        challenge_id: ChallengeId,
        nickname: str,
        timezone: str = ZONE,
        now: datetime = NOW,
    ) -> UsuarioId:
        user_id = self.person(nickname, timezone)
        assert await self.join(user_id, challenge_id, now) is JoinStatus.JOINED
        return user_id

    async def stored(self, challenge_id: ChallengeId) -> Challenge:
        challenge = await self.repository.get(challenge_id)
        assert challenge is not None
        return challenge

    async def release(self, challenge_id: ChallengeId, now: datetime = NOW) -> Challenge:
        code = await self.repository.release_code(challenge_id)
        released = await self.manage.release(code, now)
        assert released is not None
        return released

    async def details(
        self, user_id: UsuarioId, challenge_id: ChallengeId, now: datetime = NOW
    ) -> ChallengeView:
        view = await self.view.details(user_id, challenge_id, now)
        assert view is not None
        return view

    async def nicknames(self, challenge_id: ChallengeId) -> list[str]:
        return [row.nickname for row in await self.repository.members(challenge_id)]
