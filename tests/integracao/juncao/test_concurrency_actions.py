"""Junção intercalada com o que a pessoa (ou outra) faz em desafio, sala, guilda e turma.

A ação para antes de confirmar; a junção tem de esperar por ela e partir do que ela gravou.
"""

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.modulos.desafios.casos_de_uso.manage import ManageChallenges
from tehia.modulos.desafios.casos_de_uso.participate import JoinStatus, Participation
from tehia.modulos.desafios.casos_de_uso.view import ViewChallenges
from tehia.modulos.desafios.dominio.challenge import ChallengeId
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService
from tehia.modulos.guildas.casos_de_uso.guilds import JoinStatus as GuildJoin
from tehia.modulos.guildas.infra.repository import SqlGuildRepository
from tehia.modulos.pontuacao.casos_de_uso.fechar_dia import FecharDiaCasoDeUso, FecharDiaIn
from tehia.modulos.pontuacao.infra.repositorio import (
    PontuacaoRepositorioSqlAlchemy,
    RepositorioDiasSqlAlchemy,
    RepositorioSequenciasSqlAlchemy,
)
from tehia.modulos.salas.casos_de_uso.rooms import EnterStatus, RoomService
from tehia.modulos.salas.dominio.room import Mode
from tehia.modulos.salas.infra.repository import SqlRoomRepository
from tehia.modulos.turmas.casos_de_uso.promover import PromoverIn, PromoverNaTurmaCasoDeUso
from tehia.modulos.turmas.dominio.turma import TurmaId
from tehia.modulos.turmas.infra.repositorio import RepositorioTurmasSqlAlchemy
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.credenciais import digest
from tehia.shared.ids import UsuarioId
from tests.fakes.fake_relogio import FakeRelogio
from tests.integracao.juncao.support import NOW, TODAY, Database, day
from tests.integracao.juncao.test_concurrency import World, world

pytestmark = pytest.mark.integracao

__all__ = ["world"]

_SECRET = "s" * 32
_ZONE = "America/Sao_Paulo"


@asynccontextmanager
async def _committing(world: World) -> AsyncIterator[Database]:
    async with world.session() as session, session.begin():
        yield Database(session)


async def _merge_after(
    world: World, survivor: UUID, absorbed: UUID, action: Callable[[AsyncSession], Awaitable[None]]
) -> None:
    """``action`` grava e segura as travas; a junção espera o commit dela e termina."""
    async with world.session() as session, session.begin():
        await action(session)
        merge = await world.blocked(world.committed_merge(survivor, absorbed))
    assert await merge is True
    assert await world.references(absorbed) == 0


async def _lock_account(session: AsyncSession, user: UUID) -> None:
    """Como a web e o Muse: ``FOR SHARE`` na própria conta."""
    found = await session.execute(
        select(UsuarioModelo.id).where(UsuarioModelo.id == user).with_for_update(read=True)
    )
    assert found.scalar_one() == user


def _participation(session: AsyncSession) -> Participation:
    return Participation(SqlChallengeRepository(session), _SECRET, SqlActiveDays(session))


async def _challenge(
    world: World, *members: UUID, goal: int | None = None, capacity: int = 10, token: str = ""
) -> UUID:
    """O primeiro é o dono; começa hoje se há convite, senão há três dias."""
    async with _committing(world) as db:
        challenge = await db.challenge(members[0], goal=goal)
        for position, user in enumerate(members):
            await db.join(challenge, user, NOW.replace(hour=position))
            await db.nickname_if_missing(user)
        await db.run(
            "UPDATE desafios SET capacidade = :capacity, convite_resumo = :digest, "
            "inicio = :starts WHERE id = :c",
            capacity=capacity,
            digest=digest(_SECRET, token or uuid4().hex),
            starts=TODAY if token else day(-3),
            c=challenge,
        )
    return challenge


async def _members(world: World, challenge: UUID) -> list[object]:
    async with _committing(world) as db:
        rows = await db.rows(
            "SELECT usuario_id FROM participacoes WHERE desafio_id = :c ORDER BY entrou_em",
            c=challenge,
        )
    return [row[0] for row in rows]


@pytest.mark.parametrize("survivor_inside", [True, False])
async def test_absorbed_takes_the_last_place(world: World, survivor_inside: bool) -> None:
    survivor, absorbed = await world.seeded()
    owner, token = await world.account(), uuid4().hex
    members = (owner, survivor) if survivor_inside else (owner,)
    challenge = await _challenge(world, *members, capacity=len(members) + 1, token=token)

    async def join(session: AsyncSession) -> None:
        await _lock_account(session, absorbed)
        status, _ = await _participation(session).join(UsuarioId(absorbed), token, NOW)
        assert status is JoinStatus.JOINED

    await _merge_after(world, survivor, absorbed, join)

    # Uma participação por pessoa: com as duas dentro, a junção libera uma vaga.
    assert sorted(await _members(world, challenge), key=str) == sorted([owner, survivor], key=str)


async def test_absorbed_leaves_the_challenge(world: World) -> None:
    survivor, absorbed = await world.seeded()
    owner = await world.account()
    challenge = await _challenge(world, owner, absorbed)

    async def leave(session: AsyncSession) -> None:
        await _lock_account(session, absorbed)
        assert await _participation(session).leave(UsuarioId(absorbed), ChallengeId(challenge), NOW)

    await _merge_after(world, survivor, absorbed, leave)

    assert await _members(world, challenge) == [owner]


async def test_owner_removes_the_absorbed(world: World) -> None:
    """Sem a trava do desafio, a junção traria de volta quem acabou de ser removida."""
    survivor, absorbed = await world.seeded()
    owner = await world.account()
    challenge = await _challenge(world, owner, absorbed)
    async with _committing(world) as db:
        await db.mark(challenge, absorbed, -1)
        nickname = await db.value("SELECT apelido FROM apelidos WHERE usuario_id = :u", u=absorbed)
    assert isinstance(nickname, str)

    async def remove(session: AsyncSession) -> None:
        await _lock_account(session, owner)
        manage = ManageChallenges(SqlChallengeRepository(session), _SECRET, SqlActiveDays(session))
        assert await manage.remove(UsuarioId(owner), ChallengeId(challenge), nickname, NOW)

    await _merge_after(world, survivor, absorbed, remove)

    assert await _members(world, challenge) == [owner]
    assert (
        await world.value(
            "SELECT count(*) FROM dias_guardados WHERE usuario_id = :u AND dia = :d",
            u=survivor,
            d=day(-1),
        )
        == 1
    )


async def test_owner_leaves_and_the_absorbed_inherits(world: World) -> None:
    """Sem a trava do desafio, o dono ficaria sendo a conta apagada."""
    survivor, absorbed = await world.seeded()
    owner = await world.account()
    challenge = await _challenge(world, owner, absorbed)

    async def leave(session: AsyncSession) -> None:
        await _lock_account(session, owner)
        assert await _participation(session).leave(UsuarioId(owner), ChallengeId(challenge), NOW)

    await _merge_after(world, survivor, absorbed, leave)

    assert await _members(world, challenge) == [survivor]
    assert await world.value("SELECT dono_id FROM desafios WHERE id = :c", c=challenge) == survivor


async def test_goal_being_fixed_by_someone_else(world: World) -> None:
    """Sem a trava do desafio, a meta fixada agora contaria a pessoa duas vezes."""
    survivor, absorbed = await world.seeded()
    owner = await world.account()
    challenge = await _challenge(world, owner, survivor, absorbed)

    async def view(session: AsyncSession) -> None:
        await _lock_account(session, owner)
        views = ViewChallenges(SqlChallengeRepository(session), SqlActiveDays(session))
        assert await views.details(UsuarioId(owner), ChallengeId(challenge), NOW) is not None
        fixed = await Database(session).value(
            "SELECT meta FROM desafios WHERE id = :c", c=challenge
        )
        assert fixed == 13

    await _merge_after(world, survivor, absorbed, view)

    assert await world.value("SELECT meta FROM desafios WHERE id = :c", c=challenge) == 9
    assert await _members(world, challenge) == [owner, survivor]


@pytest.mark.parametrize("survivor_in_room", [True, False])
async def test_absorbed_enters_the_room(world: World, survivor_in_room: bool) -> None:
    survivor, absorbed = await world.seeded()
    owner = await world.account()
    challenge = await _challenge(world, owner, survivor, absorbed)
    if survivor_in_room:
        async with _committing(world) as db:
            await db.presence(await db.room(challenge), challenge, survivor)

    async def enter(session: AsyncSession) -> None:
        await _lock_account(session, absorbed)
        status, _ = await RoomService(SqlRoomRepository(session)).enter(
            UsuarioId(absorbed), _ZONE, challenge, Mode.NEUTRAL, NOW
        )
        assert status is EnterStatus.ENTERED

    await _merge_after(world, survivor, absorbed, enter)

    async with _committing(world) as db:
        presences = await db.rows(
            "SELECT usuario_id FROM salas_presencas WHERE desafio_id = :c", c=challenge
        )
    assert presences == [(survivor,)]
    assert await _members(world, challenge) == [owner, survivor]


# Daqui em diante, a absorvida é a linha do WhatsApp: os fluxos de lá não travam a conta.


def _guilds(session: AsyncSession) -> GuildService:
    return GuildService(SqlGuildRepository(session))


async def _guilds_of(world: World, user: UUID) -> list[UUID]:
    async with world.session() as session:
        return [guild.id for guild in await _guilds(session).guilds_of(UsuarioId(user))]


async def _web_and_phone(world: World) -> tuple[UUID, UUID]:
    return await world.account(), await world.account(phone=uuid4().hex)


async def test_absorbed_joins_a_guild(world: World) -> None:
    """Sem a trava consultiva de guilda, a linha nova sobraria com a conta apagada."""
    survivor, absorbed = await _web_and_phone(world)
    owner = await world.account()
    async with _committing(world) as db:
        guild = await _guilds(db.session).create(UsuarioId(owner), "G", NOW)
    assert guild is not None

    async def join(session: AsyncSession) -> None:
        result = await _guilds(session).join(UsuarioId(absorbed), guild.code, NOW)
        assert result.status is GuildJoin.JOINED

    await _merge_after(world, survivor, absorbed, join)

    assert await _guilds_of(world, survivor) == [guild.id]


@pytest.mark.parametrize("alone", [True, False])
async def test_absorbed_leaves_the_guild(world: World, alone: bool) -> None:
    """Sem a trava da guilda, a sobrevivente entraria na guilda que a pessoa deixou."""
    survivor, absorbed = await _web_and_phone(world)
    owner = absorbed if alone else await world.account()
    async with _committing(world) as db:
        guild = await _guilds(db.session).create(UsuarioId(owner), "G", NOW)
        assert guild is not None
        if not alone:
            await db.member(guild.id, absorbed)

    async def leave(session: AsyncSession) -> None:
        await _guilds(session).leave(UsuarioId(absorbed), guild)

    await _merge_after(world, survivor, absorbed, leave)

    assert await _guilds_of(world, survivor) == []


async def test_absorbed_is_promoted_from_the_waiting_list(world: World) -> None:
    """Sem a trava da turma, a inscrição ficaria com a conta apagada."""
    survivor, absorbed = await _web_and_phone(world)
    class_id = TurmaId(999)
    async with _committing(world) as db:
        await db.run("INSERT INTO turmas VALUES (:t, :d, 5, 5)", t=class_id, d=TODAY)
        await db.run(
            "INSERT INTO fila_espera (turma_id, usuario_id, entrou_em) VALUES (:t, :u, :now)",
            t=class_id,
            u=absorbed,
            now=NOW,
        )

    async def promote(session: AsyncSession) -> None:
        promoter = PromoverNaTurmaCasoDeUso(RepositorioTurmasSqlAlchemy(session), FakeRelogio(NOW))
        await promoter.executar(PromoverIn(class_id))

    try:
        await _merge_after(world, survivor, absorbed, promote)

        assert (
            await world.value(
                "SELECT count(*) FROM inscricoes_turma WHERE turma_id = :t AND usuario_id = :u",
                t=class_id,
                u=survivor,
            )
            == 1
        )
    finally:
        async with _committing(world) as db:
            for table in ("fila_espera", "inscricoes_turma"):
                await db.run(f"DELETE FROM {table} WHERE turma_id = :t", t=class_id)  # noqa: S608
            await db.run("DELETE FROM turmas WHERE id = :t", t=class_id)


async def test_survivor_day_being_closed(world: World) -> None:
    """Sem a trava da sequência, o dia recém-fechado colide e a junção falha."""
    survivor, absorbed = await world.account(phone=uuid4().hex), await world.account()
    yesterday = day(-1)
    async with _committing(world) as db:
        await db.run("INSERT INTO sequencias (usuario_id) VALUES (:u)", u=survivor)
        # Conta que já teve WhatsApp: guarda os dias de quando era dele.
        await db.run(
            "INSERT INTO dias (usuario_id, dia_local, pontos) VALUES (:u, :d, 3)",
            u=absorbed,
            d=yesterday.isoformat(),
        )

    async def close(session: AsyncSession) -> None:
        points = PontuacaoRepositorioSqlAlchemy(session)
        use_case = FecharDiaCasoDeUso(
            RepositorioDiasSqlAlchemy(session),
            RepositorioSequenciasSqlAlchemy(session),
            points,
            points,
            FakeRelogio(NOW),
        )
        await use_case.executar(FecharDiaIn(UsuarioId(survivor), yesterday))

    await _merge_after(world, survivor, absorbed, close)

    assert await world.value("SELECT sum(pontos) FROM dias WHERE usuario_id = :u", u=survivor) == 3
