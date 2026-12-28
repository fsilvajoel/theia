"""Corridas entre toques nas salas e contra o APAGAR, com a ordem forçada por travas."""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.desafios.casos_de_uso.participate import leave_challenge
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.modulos.salas.dominio.room import Answer, Mode, Room
from tehia.modulos.salas.infra.repository import SqlRoomRepository
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok, Resultado

from .support import (
    TIMEOUT,
    Scene,
    at,
    backend,
    enter_sequence,
    leave_sequence,
    lock_account,
    until_blocked,
)

pytestmark = pytest.mark.integracao

DAY = date(2026, 12, 28)
ROUNDS = 10


async def _enter(scene: Scene, user_id: UsuarioId, now_minutes: int = 0) -> Room:
    async with scene.work() as repository:
        room = await enter_sequence(repository, user_id, scene.challenge, now=at(now_minutes))
    assert room is not None
    return room


async def _erase_rooms(scene: Scene) -> None:
    async with scene.engine.begin() as connection:
        await connection.execute(
            text("DELETE FROM salas_sessoes WHERE desafio_id = :c"), {"c": scene.challenge}
        )


async def test_two_people_open_one_room(scene: Scene) -> None:
    for _ in range(ROUNDS):
        rooms = await asyncio.wait_for(
            asyncio.gather(_enter(scene, scene.ana), _enter(scene, scene.leo)), TIMEOUT
        )
        assert rooms[0] == rooms[1]
        assert await scene.count("salas_sessoes") == 1
        assert await scene.count("salas_presencas") == 2
        await _erase_rooms(scene)


async def test_second_opening_waits_for_the_first(scene: Scene) -> None:
    async with AsyncSession(scene.engine) as first, AsyncSession(scene.engine) as second:
        opened = await enter_sequence(SqlRoomRepository(first), scene.ana, scene.challenge)
        pid = await backend(second)
        task = asyncio.create_task(
            enter_sequence(SqlRoomRepository(second), scene.leo, scene.challenge)
        )
        await until_blocked(scene.engine, pid, task)
        await first.commit()
        assert await asyncio.wait_for(task, TIMEOUT) == opened
        await second.commit()


async def test_double_tap_makes_one_presence(scene: Scene) -> None:
    for _ in range(ROUNDS):
        await asyncio.wait_for(
            asyncio.gather(_enter(scene, scene.ana), _enter(scene, scene.ana)), TIMEOUT
        )
        assert await scene.count("salas_presencas", scene.ana) == 1
        await _erase_rooms(scene)


async def test_two_answers_at_once_save_one(scene: Scene) -> None:
    room = await _enter(scene, scene.ana)

    async def answer(value: Answer) -> bool:
        async with scene.work() as repository:
            await repository.lock_user(scene.ana)
            return await repository.answer(room.id, scene.ana, value, at(25))

    results = await asyncio.wait_for(
        asyncio.gather(answer(Answer.DONE), answer(Answer.STUCK)), TIMEOUT
    )
    assert sorted(results) == [False, True]


async def test_leaving_while_another_enters(scene: Scene) -> None:
    for _ in range(ROUNDS):
        room = await _enter(scene, scene.ana)

        async def leave(wanted: Room) -> bool:
            async with scene.work() as repository:
                return await leave_sequence(repository, scene.ana, wanted.id)

        left, joined = await asyncio.wait_for(
            asyncio.gather(leave(room), _enter(scene, scene.leo, 5)), TIMEOUT
        )
        assert left
        async with scene.work() as repository:
            assert [p.user_id for p in await repository.presences(joined.id)] == [scene.leo]
        assert await scene.count("salas_sessoes") == 1
        await _erase_rooms(scene)


async def test_last_two_leaving_together_leave_no_empty_room(scene: Scene) -> None:
    """Sem a sequência do caso de uso: ``leave`` sozinho já faz a fila."""
    room = await _enter(scene, scene.ana)
    await _enter(scene, scene.leo)
    async with AsyncSession(scene.engine) as first, AsyncSession(scene.engine) as second:
        assert await SqlRoomRepository(first).leave(room.id, scene.ana)
        pid = await backend(second)
        task = asyncio.create_task(SqlRoomRepository(second).leave(room.id, scene.leo))
        await until_blocked(scene.engine, pid, task)
        await first.commit()
        assert await asyncio.wait_for(task, TIMEOUT)
        await second.commit()
    assert await scene.count("salas_sessoes") == 0


async def test_user_queue_is_the_same_as_the_challenges(scene: Scene) -> None:
    async with AsyncSession(scene.engine) as first, AsyncSession(scene.engine) as second:
        await SqlChallengeRepository(first).lock_user(scene.ana)
        pid = await backend(second)
        task = asyncio.create_task(SqlRoomRepository(second).lock_user(scene.ana))
        await until_blocked(scene.engine, pid, task)
        await first.commit()
        await asyncio.wait_for(task, TIMEOUT)


async def test_membership_that_waited_for_a_removal_sees_it(scene: Scene) -> None:
    async with AsyncSession(scene.engine) as removing, AsyncSession(scene.engine) as entering:
        challenges = SqlChallengeRepository(removing)
        await challenges.get(scene.challenge, lock=True)
        await challenges.remove_member(scene.challenge, scene.ana)
        pid = await backend(entering)
        task = asyncio.create_task(
            SqlRoomRepository(entering).membership(scene.ana, scene.challenge, lock=True)
        )
        await until_blocked(scene.engine, pid, task)
        await removing.commit()
        assert await asyncio.wait_for(task, TIMEOUT) is None


async def test_removal_while_answering_done_does_not_deadlock(scene: Scene) -> None:
    """A saída grava o dia marcado e depois apaga a presença; a resposta, o contrário."""
    room = await _enter(scene, scene.ana)
    async with AsyncSession(scene.engine) as session, session.begin():
        await SqlChallengeRepository(session).mark(scene.challenge, scene.ana, DAY, at(1))
    async with AsyncSession(scene.engine) as answering, AsyncSession(scene.engine) as removing:
        repository = SqlRoomRepository(answering)
        await repository.lock_user(scene.ana)
        assert await repository.answer(room.id, scene.ana, Answer.DONE, at(25))
        pid = await backend(removing)
        removal = asyncio.create_task(
            leave_challenge(
                SqlChallengeRepository(removing),
                SqlActiveDays(removing),
                scene.ana,
                scene.challenge,
                at(25),
            )
        )
        await until_blocked(scene.engine, pid, removal)
        async with asyncio.timeout(TIMEOUT):
            await repository.keep_day(scene.ana, DAY)
            await answering.commit()
            assert await removal
        await removing.commit()
    assert await scene.count("dias_guardados", scene.ana) == 1
    assert await scene.count("salas_presencas", scene.ana) == 0


# APAGAR x entrar, responder e sair, nas duas ordens.

type Action = Callable[[SqlRoomRepository, Scene, Room], Awaitable[None]]


async def _do_enter(repository: SqlRoomRepository, scene: Scene, room: Room) -> None:
    await enter_sequence(repository, scene.ana, scene.challenge, Mode.TOPIC, at(5))


async def _do_answer(repository: SqlRoomRepository, scene: Scene, room: Room) -> None:
    await repository.lock_user(scene.ana)
    if await repository.attended(room.id, scene.ana) is None:
        return
    if await repository.answer(room.id, scene.ana, Answer.DONE, at(25)):
        await repository.keep_day(scene.ana, DAY)


async def _do_leave(repository: SqlRoomRepository, scene: Scene, room: Room) -> None:
    await leave_sequence(repository, scene.ana, room.id)


ACTIONS = pytest.mark.parametrize("action", [_do_enter, _do_answer, _do_leave])


async def _erase(scene: Scene, session: AsyncSession) -> Resultado[None, list[Erro]]:
    return await montar_apagar_dados(session)(scene.ana)


async def _nothing_left(scene: Scene) -> None:
    for table in ("participacoes", "salas_presencas", "dias_guardados"):
        assert await scene.count(table, scene.ana) == 0, table


@ACTIONS
async def test_deletion_arriving_during_the_action(scene: Scene, action: Action) -> None:
    room = await _enter(scene, scene.ana)
    await _enter(scene, scene.leo)
    async with AsyncSession(scene.engine) as acting, AsyncSession(scene.engine) as deleting:
        assert await lock_account(acting, scene.ana)
        await action(SqlRoomRepository(acting), scene, room)
        pid = await backend(deleting)
        deletion = asyncio.create_task(_erase(scene, deleting))
        await until_blocked(scene.engine, pid, deletion)
        await acting.commit()
        assert await asyncio.wait_for(deletion, TIMEOUT) == Ok(None)
    await _nothing_left(scene)
    assert await scene.count("salas_presencas", scene.leo) == 1


@ACTIONS
async def test_action_arriving_during_the_deletion(scene: Scene, action: Action) -> None:
    room = await _enter(scene, scene.ana)
    await _enter(scene, scene.leo)

    async def late(session: AsyncSession) -> bool:
        found = await lock_account(session, scene.ana)
        if found:
            await action(SqlRoomRepository(session), scene, room)
        await session.commit()
        return found

    async with (
        AsyncSession(scene.engine) as gate,
        AsyncSession(scene.engine) as deleting,
        AsyncSession(scene.engine) as acting,
    ):
        # O APAGAR para nas tarefas, já depois dos desafios e das salas.
        await gate.execute(text("LOCK TABLE tarefas IN ACCESS EXCLUSIVE MODE"))
        deleting_pid, acting_pid = await backend(deleting), await backend(acting)
        deletion = asyncio.create_task(_erase(scene, deleting))
        await until_blocked(scene.engine, deleting_pid, deletion)
        acted = asyncio.create_task(late(acting))
        await until_blocked(scene.engine, acting_pid, acted)
        await gate.rollback()
        assert await asyncio.wait_for(deletion, TIMEOUT) == Ok(None)
        assert await asyncio.wait_for(acted, TIMEOUT) is False
    await _nothing_left(scene)


@ACTIONS
async def test_action_without_account_lock_still_does_not_deadlock(
    scene: Scene, action: Action
) -> None:
    """As salas nunca pedem a conta: mesmo sem travá-la antes, ninguém fica em ciclo."""
    room = await _enter(scene, scene.ana)

    async def late(session: AsyncSession) -> None:
        await action(SqlRoomRepository(session), scene, room)
        await session.commit()

    async with (
        AsyncSession(scene.engine) as gate,
        AsyncSession(scene.engine) as deleting,
        AsyncSession(scene.engine) as acting,
    ):
        await gate.execute(text("LOCK TABLE tarefas IN ACCESS EXCLUSIVE MODE"))
        deleting_pid, acting_pid = await backend(deleting), await backend(acting)
        deletion = asyncio.create_task(_erase(scene, deleting))
        await until_blocked(scene.engine, deleting_pid, deletion)
        acted = asyncio.create_task(late(acting))
        await until_blocked(scene.engine, acting_pid, acted)
        await gate.rollback()
        assert await asyncio.wait_for(deletion, TIMEOUT) == Ok(None)
        await asyncio.wait_for(acted, TIMEOUT)
    await _nothing_left(scene)
