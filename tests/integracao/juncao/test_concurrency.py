"""Intercalação forçada: uma transação para com as travas na mão e a outra tem de esperar."""

import asyncio
from collections.abc import AsyncIterator, Awaitable
from dataclasses import dataclass, field
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from tehia.adaptadores.banco.account_merge import SqlAccountMerge
from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.desafios.casos_de_uso.participate import MarkStatus, Participation
from tehia.modulos.desafios.dominio.challenge import ChallengeId
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados
from tehia.shared.resultado import Err, Ok
from tests.integracao.juncao.support import NOW, TODAY, Database
from tests.integracao.web.support import URL

pytestmark = pytest.mark.integracao


@dataclass
class World:
    """Sessões que confirmam de verdade; o que sobrar sai pelo APAGAR."""

    engine: AsyncEngine
    accounts: list[UUID] = field(default_factory=list)
    tasks: list[asyncio.Task[object]] = field(default_factory=list)

    def session(self) -> AsyncSession:
        return AsyncSession(self.engine, expire_on_commit=False)

    async def account(self, *, phone: str | None = None) -> UUID:
        async with self.session() as session, session.begin():
            user = await Database(session).account(phone=phone)
        self.accounts.append(user)
        return user

    async def seeded(self) -> tuple[UUID, UUID]:
        """(sobrevivente com telefone, absorvida), cada uma com uma tarefa concluída."""
        survivor, absorbed = await self.account(phone=uuid4().hex), await self.account()
        async with self.session() as session, session.begin():
            db = Database(session)
            await db.task(survivor, "da que fica", points=3)
            await db.task(absorbed, "da absorvida", points=5)
        return survivor, absorbed

    async def value(self, query: str, **params: object) -> object:
        async with self.session() as session:
            return await session.scalar(text(query), params)

    async def references(self, user: UUID) -> int:
        async with self.session() as session:
            return sum((await Database(session).references(user)).values())

    async def merge(self, survivor: UUID, absorbed: UUID, session: AsyncSession) -> bool:
        """O que o ``confirmar`` faz: trava as duas e só então junta."""
        merger = SqlAccountMerge(session)
        if not await merger.lock_accounts(UsuarioId(survivor), UsuarioId(absorbed)):
            return False
        await merger.merge(UsuarioId(survivor), UsuarioId(absorbed), NOW)
        return True

    async def committed_merge(self, survivor: UUID, absorbed: UUID) -> bool:
        async with self.session() as session, session.begin():
            return await self.merge(survivor, absorbed, session)

    async def delete(self, user: UUID) -> None:
        async with self.session() as session:
            await montar_apagar_dados(session)(UsuarioId(user))

    async def blocked(self, action: Awaitable[object]) -> asyncio.Task[object]:
        """Começa ``action`` e só volta quando ela estiver parada numa trava do banco."""

        async def run() -> object:
            return await action

        task = asyncio.create_task(run())
        self.tasks.append(task)
        for _ in range(500):
            assert not task.done(), f"não esperou a trava: {task.result()!r}"
            waiting = await self.value(
                "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() "
                "AND wait_event_type = 'Lock'"
            )
            if waiting:
                return task
            await asyncio.sleep(0.01)
        raise AssertionError("nada ficou esperando trava")


@pytest.fixture
async def world() -> AsyncIterator[World]:
    opened = World(create_async_engine(URL))
    yield opened
    for task in opened.tasks:
        task.cancel()
    for user in opened.accounts:
        await opened.delete(user)
    await opened.engine.dispose()


class _Gate(ApagadorDadosPort):
    """Primeiro apagador: o APAGAR para aqui, já com a conta travada."""

    def __init__(self) -> None:
        self.reached = asyncio.Event()
        self.release = asyncio.Event()

    async def apagar(self, titular: TitularDados) -> None:
        self.reached.set()
        await self.release.wait()


@pytest.mark.parametrize("deleted", ["survivor", "absorbed"])
async def test_merge_waits_for_delete_and_gives_up(world: World, deleted: str) -> None:
    survivor, absorbed = await world.seeded()
    gone, stays = (survivor, absorbed) if deleted == "survivor" else (absorbed, survivor)
    gate = _Gate()
    async with world.session() as session:
        use_case = montar_apagar_dados(session)
        use_case._apagadores = (gate, *use_case._apagadores)
        deletion = asyncio.create_task(use_case(UsuarioId(gone)))
        await gate.reached.wait()
        merge = await world.blocked(world.committed_merge(survivor, absorbed))
        gate.release.set()
        await deletion

    assert await merge is False
    assert await world.references(gone) == 0
    assert await world.value("SELECT count(*) FROM tarefas WHERE usuario_id = :u", u=stays) == 1
    assert await world.value("SELECT count(*) FROM usuarios WHERE id = :u", u=stays) == 1


@pytest.mark.parametrize("deleted", ["survivor", "absorbed"])
async def test_delete_waits_for_the_merge(world: World, deleted: str) -> None:
    """Como o WhatsApp e a web apagam: exigindo a conta que viram antes."""
    survivor, absorbed = await world.seeded()
    target = survivor if deleted == "survivor" else absorbed

    async def delete() -> object:
        async with world.session() as session:
            return await montar_apagar_dados(session)(UsuarioId(target), require_account=True)

    async with world.session() as session, session.begin():
        assert await world.merge(survivor, absorbed, session)
        deletion = await world.blocked(delete())

    tasks = "SELECT count(*) FROM tarefas WHERE usuario_id IN (:s, :a)"
    # Apagar a absorvida depois da junção não diz que apagou; apagar a que ficou leva tudo.
    if deleted == "survivor":
        assert await deletion == Ok(None)
        assert await world.value(tasks, s=survivor, a=absorbed) == 0
        assert await world.references(survivor) == 0
    else:
        assert isinstance(await deletion, Err)
        assert await world.value(tasks, s=survivor, a=absorbed) == 2
    assert await world.references(absorbed) == 0


async def _challenge(world: World, user: UUID) -> UUID:
    async with world.session() as session, session.begin():
        db = Database(session)
        challenge = await db.challenge(user)
        await db.join(challenge, user)
    return challenge


async def _mark(session: AsyncSession, user: UUID, challenge: UUID) -> MarkStatus | None:
    """Como a rota da web: ``FOR SHARE`` na conta e depois o caso de uso; ``None`` é o 401."""
    locked = await session.execute(
        select(UsuarioModelo.id).where(UsuarioModelo.id == user).with_for_update(read=True)
    )
    if locked.scalar_one_or_none() is None:
        return None
    participation = Participation(SqlChallengeRepository(session), "s" * 32, SqlActiveDays(session))
    return await participation.mark(
        UsuarioId(user), "America/Sao_Paulo", ChallengeId(challenge), TODAY, NOW
    )


async def test_merge_waits_for_the_day_being_marked(world: World) -> None:
    survivor, absorbed = await world.seeded()
    challenge = await _challenge(world, absorbed)

    async with world.session() as session, session.begin():
        assert await _mark(session, absorbed, challenge) is MarkStatus.DONE
        merge = await world.blocked(world.committed_merge(survivor, absorbed))

    assert await merge is True
    marks = "SELECT count(*) FROM marcacoes WHERE desafio_id = :c AND usuario_id = :u"
    assert await world.value(marks, c=challenge, u=survivor) == 1
    assert await world.references(absorbed) == 0


async def test_marking_during_the_merge_finds_no_account(world: World) -> None:
    survivor, absorbed = await world.seeded()
    challenge = await _challenge(world, absorbed)

    async def mark() -> MarkStatus | None:
        async with world.session() as session, session.begin():
            return await _mark(session, absorbed, challenge)

    async with world.session() as session, session.begin():
        assert await world.merge(survivor, absorbed, session)
        marking = await world.blocked(mark())

    assert await marking is None
    assert (
        await world.value("SELECT count(*) FROM marcacoes WHERE desafio_id = :c", c=challenge) == 0
    )
    assert await world.references(absorbed) == 0


@pytest.mark.parametrize("reversed_roles", [False, True])
async def test_two_merges_of_the_same_pair(world: World, reversed_roles: bool) -> None:
    survivor, absorbed = await world.seeded()
    other = (absorbed, survivor) if reversed_roles else (survivor, absorbed)

    async with world.session() as session, session.begin():
        assert await world.merge(survivor, absorbed, session)
        second = await world.blocked(world.committed_merge(*other))

    assert await second is False
    assert await world.value("SELECT count(*) FROM tarefas WHERE usuario_id = :u", u=survivor) == 2
    assert (
        await world.value(
            "SELECT sum(pontos) FROM pontos_eventos WHERE usuario_id = :u", u=survivor
        )
        == 8
    )


async def test_two_merges_into_the_same_account(world: World) -> None:
    survivor, first = await world.seeded()
    second = await world.account()
    async with world.session() as session, session.begin():
        await Database(session).task(second, "da outra", points=1)

    async with world.session() as session, session.begin():
        assert await world.merge(survivor, first, session)
        waiting = await world.blocked(world.committed_merge(survivor, second))

    assert await waiting is True
    assert await world.value("SELECT count(*) FROM tarefas WHERE usuario_id = :u", u=survivor) == 3
    assert (
        await world.value(
            "SELECT sum(pontos) FROM pontos_eventos WHERE usuario_id = :u", u=survivor
        )
        == 9
    )
