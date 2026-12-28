"""SQL do aviso no Postgres e o envio depois do commit."""

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.apps.worker.salas_avisos import send_room_notices
from tehia.modulos.salas.dominio.notice import NoticeCandidate
from tehia.modulos.salas.infra.notices import SqlNoticeRepository
from tehia.shared.assuntos import Topic
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.email import EmailPort
from tests.fakes.accounts import FakeEmail
from tests.fakes.fake_relogio import FakeRelogio
from tests.integracao.desafios.support import NOW, TODAY, add_challenge, add_person, open_engine

pytestmark = pytest.mark.integracao

SECRET = "s" * 32
BASE = "https://tehia.test"


@dataclass
class Scene:
    engine: AsyncEngine
    people: list[UsuarioId] = field(default_factory=list)

    async def execute(self, statement: str, **params: object) -> None:
        async with AsyncSession(self.engine) as session, session.begin():
            await session.execute(text(statement), params)

    async def person(self, *emails: str) -> UsuarioId:
        async with AsyncSession(self.engine) as session, session.begin():
            user_id = await add_person(session)
        self.people.append(user_id)
        for email in emails:
            await self.execute(
                "INSERT INTO acessos (tipo, identificador, usuario_id, criado_em) "
                "VALUES ('email', :email, :id, :now)",
                email=email,
                id=user_id,
                now=NOW,
            )
        return user_id

    async def member(self, name: str) -> UsuarioId:
        return await self.person(f"{name}-{uuid4().hex}@exemplo.com")

    async def challenge(self, *members: UsuarioId) -> UUID:
        async with AsyncSession(self.engine) as session, session.begin():
            return await add_challenge(session, [(member, NOW) for member in members])

    async def room(self, challenge_id: UUID, *present: UsuarioId, start: datetime = NOW) -> UUID:
        room_id = uuid4()
        await self.execute(
            "UPDATE salas_sessoes SET vigente = FALSE WHERE desafio_id = :id", id=challenge_id
        )
        await self.execute(
            "INSERT INTO salas_sessoes (id, desafio_id, inicio, fim) "
            "VALUES (:id, :challenge, :start, :end)",
            id=room_id,
            challenge=challenge_id,
            start=start,
            end=start + timedelta(minutes=25),
        )
        for user_id in present:
            await self.execute(
                "INSERT INTO salas_presencas "
                "(sessao_id, desafio_id, usuario_id, modo, entrou_em) "
                "VALUES (:room, :challenge, :user, 'neutro', :start)",
                room=room_id,
                challenge=challenge_id,
                user=user_id,
                start=start,
            )
        return room_id

    async def turn_on(self, user_id: UsuarioId) -> None:
        async with AsyncSession(self.engine) as session, session.begin():
            await SqlNoticeRepository(session).turn_on(user_id, NOW)

    async def candidates(self, now: datetime = NOW) -> list[NoticeCandidate]:
        async with AsyncSession(self.engine) as session:
            found = await SqlNoticeRepository(session).candidates(now)
        return [c for c in found if c.user_id in self.people]

    async def claim(self, user_id: UsuarioId, day: date = TODAY) -> bool:
        async with AsyncSession(self.engine) as session, session.begin():
            return await SqlNoticeRepository(session).claim(user_id, day, NOW)

    async def sent_days(self, user_id: UsuarioId) -> list[date]:
        async with AsyncSession(self.engine) as session:
            found = await session.execute(
                text("SELECT dia FROM salas_avisos_enviados WHERE usuario_id = :id ORDER BY dia"),
                {"id": user_id},
            )
            return list(found.scalars())

    async def send(self, email: EmailPort, now: datetime = NOW) -> int:
        return await send_room_notices(self.engine, email, SECRET, BASE, FakeRelogio(now))


@pytest.fixture
async def scene() -> AsyncIterator[Scene]:
    async with open_engine() as engine:
        created = Scene(engine)
        try:
            yield created
        finally:
            for user_id in created.people:
                await created.execute("DELETE FROM acessos WHERE usuario_id = :id", id=user_id)


async def test_liga_e_desliga(scene: Scene) -> None:
    ana = await scene.member("ana")
    async with AsyncSession(scene.engine) as session, session.begin():
        repository = SqlNoticeRepository(session)
        assert await repository.is_on(ana) is False
        await repository.turn_on(ana, NOW)
        await repository.turn_on(ana, NOW + timedelta(days=1))
        assert await repository.is_on(ana) is True
        linked = await session.execute(
            text("SELECT ligado_em FROM salas_avisos_ligados WHERE usuario_id = :id"), {"id": ana}
        )
        assert list(linked.scalars()) == [NOW]
        await repository.turn_off(ana)
        await repository.turn_off(ana)
        await repository.turn_off(UsuarioId(uuid4()))
        assert await repository.is_on(ana) is False


async def test_candidato_traz_email_menor_fuso_desafio_e_sessao(scene: Scene) -> None:
    ana = await scene.member("ana")
    leo = await scene.person(f"z-{uuid4().hex}@exemplo.com", f"a-{uuid4().hex}@exemplo.com")
    challenge_id = await scene.challenge(ana, leo)
    room_id = await scene.room(challenge_id, ana)
    await scene.turn_on(leo)

    (found,) = await scene.candidates()

    assert found.user_id == leo
    assert found.email.startswith("a-")
    assert found.timezone == "America/Sao_Paulo"
    assert found.challenge.id == challenge_id
    assert found.challenge.topic is Topic.READING
    assert (found.challenge.starts_on, found.challenge.duration) == (TODAY, 7)
    assert found.challenge.released is True
    assert (found.room.id, found.room.starts_at) == (room_id, NOW)
    assert found.room.ends_at == NOW + timedelta(minutes=25)


async def test_quem_nao_e_candidato(scene: Scene) -> None:
    ana = await scene.member("ana")
    desligado = await scene.member("desligado")
    sem_email = await scene.person()
    de_fora = await scene.member("fora")
    challenge_id = await scene.challenge(ana, desligado, sem_email)
    await scene.room(challenge_id, ana)
    for user_id in (ana, sem_email, de_fora):
        await scene.turn_on(user_id)

    assert await scene.candidates() == []


async def test_sessao_vazia_vencida_ou_desafio_nao_liberado_nao_avisa(scene: Scene) -> None:
    ana, leo = await scene.member("ana"), await scene.member("leo")
    await scene.turn_on(leo)
    empty = await scene.challenge(ana, leo)
    await scene.room(empty)
    expired = await scene.challenge(ana, leo)
    await scene.room(expired, ana, start=NOW - timedelta(minutes=25))
    locked = await scene.challenge(ana, leo)
    await scene.room(locked, ana)
    await scene.execute("UPDATE desafios SET liberado_em = NULL WHERE id = :id", id=locked)

    assert await scene.candidates() == []


async def test_claim_simultaneo_da_um_so(scene: Scene) -> None:
    for _ in range(10):
        ana = await scene.member("ana")
        assert sorted(await asyncio.gather(scene.claim(ana), scene.claim(ana))) == [False, True]
    assert await scene.claim(ana, TODAY + timedelta(days=1)) is True


async def test_claim_de_conta_apagada_ou_sendo_apagada_nao_falha_nem_espera(scene: Scene) -> None:
    assert await scene.claim(UsuarioId(uuid4())) is False
    ana = await scene.member("ana")
    async with AsyncSession(scene.engine) as deleting, deleting.begin():
        await deleting.execute(text("DELETE FROM usuarios WHERE id = :id"), {"id": ana})
        async with asyncio.timeout(5):
            assert await scene.claim(ana) is False
        await deleting.rollback()


async def test_purge_apaga_so_os_anteriores(scene: Scene) -> None:
    ana = await scene.member("ana")
    for day in (date(2000, 1, 1), date(2000, 1, 2)):
        assert await scene.claim(ana, day)

    async with AsyncSession(scene.engine) as session, session.begin():
        removed = await SqlNoticeRepository(session).purge(date(2000, 1, 2))

    assert removed == 1
    assert await scene.sent_days(ana) == [date(2000, 1, 2)]


async def test_um_email_por_dia_para_quem_ligou_e_esta_fora(scene: Scene) -> None:
    ana, leo = await scene.member("ana"), await scene.member("leo")
    first = await scene.challenge(ana, leo)
    second = await scene.challenge(ana, leo)
    await scene.room(first, ana)
    await scene.room(second, ana)
    mail = FakeEmail()

    assert await scene.send(mail) == 0
    await scene.turn_on(leo)
    await scene.turn_on(ana)
    assert await scene.send(mail) == 1
    assert await scene.send(mail) == 0
    await scene.room(second, ana, start=NOW + timedelta(hours=1))
    assert await scene.send(mail, NOW + timedelta(hours=1)) == 0
    await scene.room(second, ana, start=NOW + timedelta(days=1))
    assert await scene.send(mail, NOW + timedelta(days=1)) == 1

    assert [sent.to.split("-")[0] for sent in mail.sent] == ["leo", "leo"]


async def test_envio_so_depois_do_commit_e_falha_nao_repete(scene: Scene) -> None:
    ana, leo = await scene.member("ana"), await scene.member("leo")
    await scene.room(await scene.challenge(ana, leo), ana)
    await scene.turn_on(leo)
    seen: list[list[date]] = []

    class _Probe(EmailPort):
        async def send(self, to: str, subject: str, body: str) -> None:
            # Outra conexão só vê a reserva se a transação já foi confirmada.
            seen.append(await scene.sent_days(leo))
            raise RuntimeError("fora do ar")

    assert await scene.send(_Probe()) == 0
    assert await scene.send(_Probe()) == 0
    assert seen == [[TODAY]]
