"""Corridas com Postgres real, com a ordem forçada por travas seguradas em outra transação."""

import asyncio
from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Final
from uuid import uuid4

import pytest
from httpx import Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.desafios.casos_de_uso.participate import JoinStatus, Participation
from tehia.modulos.desafios.dominio.challenge import ChallengeId, invite_token
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.shared.credenciais import digest
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok, Resultado
from tests.integracao.web.support import TODAY as WEB_TODAY
from tests.integracao.web.support import Person, World

from .support import NOW, add_challenge, add_person, open_engine

pytestmark = pytest.mark.integracao

SECRET: Final = "s" * 32
TIMEOUT: Final = 15.0


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    async with open_engine() as created:
        yield created


async def _wait_blocked[T](engine: AsyncEngine, count: int, task: asyncio.Task[T]) -> None:
    """Espera ``count`` conexões paradas em trava, sem que ``task`` tenha passado direto."""
    query = text(
        "SELECT count(*) FROM pg_stat_activity "
        "WHERE datname = current_database() AND wait_event_type = 'Lock'"
    )
    async with asyncio.timeout(TIMEOUT):
        while True:
            assert not task.done(), f"não esperou a trava: {task.result()!r}"
            async with engine.connect() as connection:
                if (await connection.execute(query)).scalar_one() >= count:
                    return
            await asyncio.sleep(0.02)


def _participation(session: AsyncSession) -> Participation:
    return Participation(SqlChallengeRepository(session), SECRET, SqlActiveDays(session))


async def test_last_seat_goes_to_one_person(engine: AsyncEngine) -> None:
    async with AsyncSession(engine) as session:
        people = [await add_person(session) for _ in range(5)]
        challenge_id = await add_challenge(session, [(user_id, NOW) for user_id in people[:3]])
        token = invite_token(SECRET, challenge_id, 1)
        repository = SqlChallengeRepository(session)
        challenge = await repository.get(challenge_id)
        assert challenge is not None
        await repository.save(challenge, digest(SECRET, token))
        await session.execute(
            text("UPDATE desafios SET capacidade = 4 WHERE id = :c"), {"c": challenge_id}
        )
        await session.commit()
    leo, rui = people[3], people[4]

    async def late_join() -> tuple[JoinStatus, ChallengeId | None]:
        async with AsyncSession(engine) as other, other.begin():
            return await _participation(other).join(rui, token, NOW)

    async with AsyncSession(engine) as first:
        assert await _participation(first).join(leo, token, NOW) == (
            JoinStatus.JOINED,
            challenge_id,
        )
        second = asyncio.create_task(late_join())
        await _wait_blocked(engine, 1, second)
        await first.commit()

    assert await asyncio.wait_for(second, TIMEOUT) == (JoinStatus.FULL, challenge_id)
    async with AsyncSession(engine) as session:
        members = await SqlChallengeRepository(session).members(challenge_id)
    assert {member.user_id for member in members} == set(people[:4])


async def test_crossed_account_deletions_do_not_deadlock(engine: AsyncEngine) -> None:
    later = NOW + timedelta(hours=1)
    async with AsyncSession(engine) as session:
        ana, leo = await add_person(session), await add_person(session)
        # Cada pessoa entrou primeiro no próprio desafio: percorrem os dois em ordem oposta.
        first = await add_challenge(session, [(ana, NOW), (leo, later)])
        second = await add_challenge(session, [(leo, NOW), (ana, later)])
        await session.commit()

    async def erase(user_id: UsuarioId) -> Resultado[None, list[Erro]]:
        async with AsyncSession(engine) as other:
            return await montar_apagar_dados(other)(user_id)

    async with AsyncSession(engine) as gate:
        # Segura toda escrita em participações: cada exclusão para já com o que travou.
        await gate.execute(text("LOCK TABLE participacoes IN EXCLUSIVE MODE"))
        erase_ana = asyncio.create_task(erase(ana))
        await _wait_blocked(engine, 1, erase_ana)
        erase_leo = asyncio.create_task(erase(leo))
        await _wait_blocked(engine, 2, erase_leo)
        await gate.rollback()

    results = await asyncio.wait_for(
        asyncio.gather(erase_ana, erase_leo, return_exceptions=True), TIMEOUT
    )
    assert list(results) == [Ok(None), Ok(None)]
    async with AsyncSession(engine) as session:
        repository = SqlChallengeRepository(session)
        assert [await repository.get(first), await repository.get(second)] == [None, None]


async def _leftovers(world: World, person: Person) -> list[object]:
    """Tudo o que ainda aponta para a pessoa nas tabelas do grupo."""
    return await world.column(
        "SELECT id FROM desafios WHERE dono_id = :id OR criador_id = :id "
        "UNION ALL SELECT desafio_id FROM participacoes WHERE usuario_id = :id",
        id=person.user_id,
    )


def _create(person: Person) -> asyncio.Task[Response]:
    body = {"topic": "leitura", "duration": 7, "starts_on": WEB_TODAY.isoformat()}
    return asyncio.create_task(person.post("/desafios", body))


def _delete(person: Person) -> asyncio.Task[Response]:
    return asyncio.create_task(
        person.client.request("DELETE", "/api/eu", json={"confirm": "APAGAR"})
    )


async def test_creation_arriving_during_deletion_leaves_no_orphan(world: World) -> None:
    person = await world.person(f"nina{uuid4().hex[:4]}")
    async with AsyncSession(world.engine) as gate:
        # A exclusão para nas tarefas, depois de já ter passado pelos desafios.
        await gate.execute(text("LOCK TABLE tarefas IN ACCESS EXCLUSIVE MODE"))
        deletion = _delete(person)
        await _wait_blocked(world.engine, 1, deletion)
        creation = _create(person)
        await _wait_blocked(world.engine, 2, creation)
        await gate.rollback()

    assert (await asyncio.wait_for(deletion, TIMEOUT)).status_code == 204
    assert (await asyncio.wait_for(creation, TIMEOUT)).status_code == 401
    assert await _leftovers(world, person) == []


async def test_deletion_arriving_during_creation_leaves_no_orphan(world: World) -> None:
    person = await world.person(f"otto{uuid4().hex[:4]}")
    async with AsyncSession(world.engine) as gate:
        # A criação para com o desafio gravado e ainda sem a participação.
        await gate.execute(text("LOCK TABLE participacoes IN EXCLUSIVE MODE"))
        creation = _create(person)
        await _wait_blocked(world.engine, 1, creation)
        deletion = _delete(person)
        await _wait_blocked(world.engine, 2, deletion)
        await gate.rollback()

    assert (await asyncio.wait_for(creation, TIMEOUT)).status_code == 201
    assert (await asyncio.wait_for(deletion, TIMEOUT)).status_code == 204
    assert await _leftovers(world, person) == []
