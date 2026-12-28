"""Cada método da porta no Postgres, com a semântica de ``tests/fakes/rooms.py``."""

from datetime import date, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.desafios.dominio.challenge import ChallengeId
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.modulos.salas.dominio.room import Answer, Mode, RoomChallenge, RoomId
from tehia.modulos.salas.providers.repository import AttendedRoom, Membership
from tehia.shared.assuntos import Topic
from tehia.shared.ids import UsuarioId
from tests.integracao.desafios.support import NOW, TODAY, ZONE

from .support import TEN, Scene, at, enter_sequence, leave_sequence, new_room

pytestmark = pytest.mark.integracao

DAY = date(2026, 12, 28)


async def test_membership(scene: Scene) -> None:
    expected = Membership(RoomChallenge(scene.challenge, Topic.READING, TODAY, 7, ZONE, True), NOW)
    async with scene.work() as repository:
        await repository.lock_user(scene.ana)
        assert await repository.membership(scene.ana, scene.challenge) == expected
        assert await repository.membership(scene.ana, scene.challenge, lock=True) == expected
        outsider = UsuarioId(uuid4())
        assert await repository.membership(outsider, scene.challenge) is None
        assert await repository.membership(scene.ana, uuid4(), lock=True) is None


async def test_one_open_room_per_challenge(scene: Scene) -> None:
    first = new_room(scene.challenge)
    async with scene.work() as repository:
        assert await repository.current_room(scene.challenge, TEN) is None
        assert await repository.create_room(first, TEN)
        await repository.enter(first, scene.ana, Mode.NEUTRAL, TEN)
        assert await repository.current_room(scene.challenge, at(24)) == first
        assert await repository.current_room(scene.challenge, at(25)) is None
        assert not await repository.create_room(new_room(scene.challenge, at(10)), at(10))
        second = new_room(scene.challenge, at(25))
        assert await repository.create_room(second, at(25))
        await repository.enter(second, scene.leo, Mode.NEUTRAL, at(25))
        assert await repository.current_room(scene.challenge, at(25)) == second
    async with scene.engine.connect() as connection:
        current = await connection.execute(
            text("SELECT id FROM salas_sessoes WHERE desafio_id = :c AND vigente"),
            {"c": scene.challenge},
        )
        assert list(current.scalars()) == [second.id]


async def test_empty_room_is_not_open(scene: Scene) -> None:
    empty, fresh = new_room(scene.challenge), new_room(scene.challenge, at(10))
    async with scene.work() as repository:
        assert await repository.create_room(empty, TEN)
        assert await repository.current_room(scene.challenge, TEN) is None
        assert await repository.create_room(fresh, at(10))
        await repository.enter(fresh, scene.leo, Mode.NEUTRAL, at(10))
        assert await repository.current_room(scene.challenge, at(10)) == fresh
    assert await scene.count("salas_sessoes") == 1


async def test_enter_twice_keeps_one_presence_and_changes_mode(scene: Scene) -> None:
    room = new_room(scene.challenge)
    async with scene.work() as repository:
        assert await repository.create_room(room, TEN)
        assert await repository.enter(room, scene.ana, Mode.NEUTRAL, TEN)
        assert await repository.enter(room, scene.leo, Mode.NEUTRAL, at(10))
        assert not await repository.enter(room, scene.ana, Mode.TOPIC, at(11))
        found = await repository.presences(room.id)
    assert [(p.user_id, p.mode, p.entered_at) for p in found] == [
        (scene.ana, Mode.TOPIC, TEN),
        (scene.leo, Mode.NEUTRAL, at(10)),
    ]
    assert [p.nickname[:3] for p in found] == ["Ana", "Leo"]
    assert await scene.count("salas_presencas", scene.ana) == 1


async def test_attended_unanswered_and_answer(scene: Scene) -> None:
    old, recent = new_room(scene.challenge), new_room(scene.challenge, at(60))
    since = at(85) - timedelta(days=3)
    async with scene.work() as repository:
        for room in (old, recent):
            assert await repository.create_room(room, room.starts_at)
            await repository.enter(room, scene.ana, Mode.TOPIC, room.starts_at)
        assert await repository.attended(old.id, scene.ana) == AttendedRoom(old, Mode.TOPIC, None)
        assert await repository.attended(old.id, scene.leo) is None
        assert await repository.attended(RoomId(uuid4()), scene.ana) is None

        async def ended(user_id: UsuarioId, minutes: int) -> list[RoomId]:
            found = await repository.unanswered(user_id, scene.challenge, at(minutes), since)
            return [item.room.id for item in found]

        assert await ended(scene.ana, 24) == []
        assert await ended(scene.ana, 25) == [old.id]
        assert await ended(scene.ana, 85) == [recent.id, old.id]
        assert await ended(scene.leo, 85) == []
        assert await repository.unanswered(scene.ana, scene.challenge, at(85), at(26)) == [
            AttendedRoom(recent, Mode.TOPIC, None)
        ]
        assert not await repository.answer(old.id, scene.leo, Answer.DONE, at(25))
        assert await repository.answer(old.id, scene.ana, Answer.STUCK, at(25))
        assert not await repository.answer(old.id, scene.ana, Answer.DONE, at(26))
        assert await repository.attended(old.id, scene.ana) == AttendedRoom(
            old, Mode.TOPIC, Answer.STUCK
        )
        assert await ended(scene.ana, 85) == [recent.id]


async def test_keep_day_and_has_mark(scene: Scene) -> None:
    async with AsyncSession(scene.engine) as session, session.begin():
        await SqlChallengeRepository(session).mark(scene.challenge, scene.ana, DAY, TEN)
    async with scene.work() as repository:
        await repository.keep_day(scene.ana, DAY)
        await repository.keep_day(scene.ana, DAY)
        assert await repository.has_mark(scene.challenge, scene.ana, DAY)
        assert not await repository.has_mark(scene.challenge, scene.leo, DAY)
        assert not await repository.has_mark(scene.challenge, scene.ana, TODAY)
    assert await scene.count("dias_guardados", scene.ana) == 1


async def test_leave(scene: Scene) -> None:
    async with scene.work() as repository:
        room = await enter_sequence(repository, scene.ana, scene.challenge)
    async with scene.work() as repository:
        await enter_sequence(repository, scene.leo, scene.challenge, now=at(5))
    assert room is not None
    async with scene.work() as repository:
        assert await leave_sequence(repository, scene.ana, room.id)
        assert [p.user_id for p in await repository.presences(room.id)] == [scene.leo]
        assert not await repository.leave(room.id, scene.ana)
        assert not await repository.leave(room.id, scene.rui)
        assert await repository.current_room(scene.challenge, at(10)) == room
        assert await repository.leave(room.id, scene.leo)
        assert await repository.current_room(scene.challenge, at(10)) is None
    async with scene.work() as repository:
        again = await enter_sequence(repository, scene.rui, scene.challenge, now=at(12))
    assert again is not None
    assert (again.starts_at, again.ends_at) == (at(12), at(37))


async def test_answered_presence_does_not_leave(scene: Scene) -> None:
    async with scene.work() as repository:
        room = await enter_sequence(repository, scene.ana, scene.challenge)
        assert room is not None
        assert await repository.answer(room.id, scene.ana, Answer.PROGRESS, at(25))
        assert not await repository.leave(room.id, scene.ana)
    assert await scene.count("salas_presencas", scene.ana) == 1


async def test_remove_member_erases_presence_and_answer_but_keeps_day(scene: Scene) -> None:
    async with scene.work() as repository:
        room = await enter_sequence(repository, scene.ana, scene.challenge)
        assert room is not None
        await repository.answer(room.id, scene.ana, Answer.DONE, at(25))
        await repository.keep_day(scene.ana, DAY)
    async with AsyncSession(scene.engine) as session, session.begin():
        await SqlChallengeRepository(session).remove_member(ChallengeId(scene.challenge), scene.ana)
    assert await scene.count("salas_presencas", scene.ana) == 0
    assert await scene.count("dias_guardados", scene.ana) == 1


async def test_deleting_challenge_takes_rooms_and_presences(scene: Scene) -> None:
    async with scene.work() as repository:
        await enter_sequence(repository, scene.ana, scene.challenge)
    async with AsyncSession(scene.engine) as session, session.begin():
        await SqlChallengeRepository(session).delete(scene.challenge)
    assert await scene.count("salas_sessoes") == 0
    assert await scene.count("salas_presencas") == 0
