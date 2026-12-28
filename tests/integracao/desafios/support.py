"""Engine, pessoas e desafios gravados direto no Postgres, com limpeza do que foi confirmado."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime
from typing import Final
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId, Topic
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.shared.ids import UsuarioId
from tests.integracao.web.support import URL

ZONE: Final = "America/Sao_Paulo"
# Meio-dia em São Paulo.
NOW: Final = datetime(2026, 12, 27, 15, tzinfo=UTC)
TODAY: Final = date(2026, 12, 27)
TIMEOUT: Final = 15.0

_CHANNEL: Final = "teste_sql_desafio"
_OWNERS: Final = f"SELECT id FROM usuarios WHERE canal = '{_CHANNEL}'"  # noqa: S608
_CLEANUP: Final = (
    f"DELETE FROM desafios WHERE dono_id IN ({_OWNERS})",  # noqa: S608
    f"DELETE FROM pontos_eventos WHERE usuario_id IN ({_OWNERS})",  # noqa: S608
    f"DELETE FROM usuarios WHERE canal = '{_CHANNEL}'",  # noqa: S608
)


@asynccontextmanager
async def open_engine() -> AsyncIterator[AsyncEngine]:
    """Engine próprio; na saída apaga o que os testes confirmaram."""
    engine = create_async_engine(URL)
    try:
        yield engine
    finally:
        async with engine.begin() as connection:
            for statement in _CLEANUP:
                await connection.execute(text(statement))
        await engine.dispose()


async def wait_blocked[T](engine: AsyncEngine, count: int, task: asyncio.Task[T]) -> None:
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


async def add_person(session: AsyncSession) -> UsuarioId:
    """Usuário fictício, marcado para a limpeza."""
    user_id = UsuarioId(uuid4())
    await session.execute(
        text(
            "INSERT INTO usuarios (id, canal, telefone, fuso, status, consentiu_em, criado_em) "
            "VALUES (:id, :channel, :phone, :zone, 'ativo', :now, :now)"
        ),
        {"id": user_id, "channel": _CHANNEL, "phone": uuid4().hex, "zone": ZONE, "now": NOW},
    )
    return user_id


async def add_challenge(
    session: AsyncSession, members: list[tuple[UsuarioId, datetime]]
) -> ChallengeId:
    """Desafio de 7 dias que começa hoje; quem conduz e criou é a primeira pessoa."""
    repository = SqlChallengeRepository(session)
    challenge = Challenge(
        id=ChallengeId(uuid4()),
        owner_id=members[0][0],
        topic=Topic.READING,
        duration=7,
        starts_on=TODAY,
        timezone=ZONE,
        capacity=10,
        invite_version=1,
        released=True,
        goal=None,
        next_id=None,
    )
    assert await repository.create(challenge, uuid4().hex, uuid4().hex, NOW)
    for user_id, joined_at in members:
        await repository.add_member(challenge.id, user_id, joined_at)
    return challenge.id
