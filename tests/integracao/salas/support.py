"""Cena das salas no Postgres: Ana, Léo e Rui num desafio de leitura, e a sequência de travas."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Final
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.modulos.desafios.dominio.challenge import ChallengeId
from tehia.modulos.salas.dominio.room import SESSION_LENGTH, Mode, Room, RoomId
from tehia.modulos.salas.infra.repository import SqlRoomRepository
from tehia.shared.ids import UsuarioId
from tests.integracao.desafios.support import NOW, add_challenge, add_person, open_engine

# 28/12, 10:00 em São Paulo.
TEN: Final = datetime(2026, 12, 28, 13, tzinfo=UTC)
TIMEOUT: Final = 15.0


def at(minutes: int) -> datetime:
    return TEN + timedelta(minutes=minutes)


def new_room(challenge_id: ChallengeId, starts_at: datetime = TEN) -> Room:
    return Room(RoomId(uuid4()), challenge_id, starts_at, starts_at + SESSION_LENGTH)


@dataclass(frozen=True, slots=True)
class Scene:
    engine: AsyncEngine
    ana: UsuarioId
    leo: UsuarioId
    rui: UsuarioId
    challenge: ChallengeId

    @asynccontextmanager
    async def work(self) -> AsyncIterator[SqlRoomRepository]:
        """Uma transação, confirmada na saída."""
        async with AsyncSession(self.engine) as session, session.begin():
            yield SqlRoomRepository(session)

    async def count(self, table: str, user_id: UsuarioId | None = None) -> int:
        where = "usuario_id = :id" if user_id is not None else "desafio_id = :id"
        query = text(f"SELECT count(*) FROM {table} WHERE {where}")  # noqa: S608
        async with self.engine.connect() as connection:
            found = await connection.execute(query, {"id": user_id or self.challenge})
            return int(found.scalar_one())


@asynccontextmanager
async def open_scene() -> AsyncIterator[Scene]:
    async with open_engine() as engine:
        async with AsyncSession(engine) as session, session.begin():
            people: list[UsuarioId] = []
            for name in ("Ana", "Leo", "Rui"):
                user_id = await add_person(session)
                await session.execute(
                    text(
                        "INSERT INTO apelidos (usuario_id, apelido, criado_em) "
                        "VALUES (:id, :name, :now)"
                    ),
                    {"id": user_id, "name": f"{name}{uuid4().hex[:8]}", "now": NOW},
                )
                people.append(user_id)
            challenge = await add_challenge(session, [(user_id, NOW) for user_id in people])
        ana, leo, rui = people
        try:
            yield Scene(engine, ana, leo, rui, challenge)
        finally:
            async with engine.begin() as connection:
                for table in ("apelidos", "dias_guardados"):
                    await connection.execute(
                        text(f"DELETE FROM {table} WHERE usuario_id = ANY(:ids)"),  # noqa: S608
                        {"ids": people},
                    )


async def enter_sequence(
    repository: SqlRoomRepository,
    user_id: UsuarioId,
    challenge_id: ChallengeId,
    mode: Mode = Mode.NEUTRAL,
    now: datetime = TEN,
) -> Room | None:
    """A sequência de chamadas da porta que o caso de uso ``enter`` faz."""
    await repository.lock_user(user_id)
    if await repository.membership(user_id, challenge_id, lock=True) is None:
        return None
    room = await repository.current_room(challenge_id, now)
    if room is None:
        room = new_room(challenge_id, now)
        if not await repository.create_room(room, now):
            room = await repository.current_room(challenge_id, now)
            assert room is not None
    await repository.enter(room, user_id, mode, now)
    return room


async def leave_sequence(
    repository: SqlRoomRepository, user_id: UsuarioId, room_id: RoomId
) -> bool:
    """Como ``leave``: pessoa, depois desafio."""
    await repository.lock_user(user_id)
    attended = await repository.attended(room_id, user_id)
    if attended is None:
        return False
    await repository.membership(user_id, attended.room.challenge_id, lock=True)
    return await repository.leave(room_id, user_id)


async def lock_account(session: AsyncSession, user_id: UsuarioId) -> bool:
    """O mesmo ``FOR SHARE`` que a rota web faz antes de gravar em nome da pessoa."""
    found = await session.execute(
        text("SELECT id FROM usuarios WHERE id = :id FOR SHARE"), {"id": user_id}
    )
    return found.scalar_one_or_none() is not None


async def backend(session: AsyncSession) -> int:
    return int((await session.execute(text("SELECT pg_backend_pid()"))).scalar_one())


async def until_blocked[T](engine: AsyncEngine, pid: int, task: asyncio.Task[T]) -> None:
    """Espera a conexão ``pid`` parar numa trava: é o que fixa a intercalação."""
    query = text("SELECT wait_event_type FROM pg_stat_activity WHERE pid = :pid")
    async with asyncio.timeout(TIMEOUT):
        while True:
            assert not task.done(), f"não esperou a trava: {task.result()!r}"
            async with engine.connect() as connection:
                if (await connection.execute(query, {"pid": pid})).scalar() == "Lock":
                    return
            await asyncio.sleep(0.02)
