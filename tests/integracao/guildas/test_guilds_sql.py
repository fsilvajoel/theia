"""Guildas no Postgres: apelido único, limites, ranking pela visão e saída."""

import os
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from tehia.modulos.guildas.casos_de_uso.guilds import GuildService, JoinStatus, NicknameStatus
from tehia.modulos.guildas.infra.exclusao import ApagadorGuildasSQL
from tehia.modulos.guildas.infra.repository import SqlGuildRepository
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.exclusao import TitularDados

pytestmark = pytest.mark.integracao

NOW = datetime(2027, 1, 10, 15, 0, tzinfo=UTC)


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """Tudo numa transação desfeita no fim."""
    engine = create_async_engine(
        os.environ.get(
            "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
        )
    )
    async with AsyncSession(engine) as open_session:
        yield open_session
        await open_session.rollback()
    await engine.dispose()


async def _points(session: AsyncSession, user: UsuarioId, day: str, points: list[int]) -> None:
    for value in points:
        await session.execute(
            text(
                "INSERT INTO pontos_eventos (id, usuario_id, tarefa_id, pontos, dia_local) "
                "VALUES (:id, :user, :task, :points, :day)"
            ),
            {"id": uuid4(), "user": user, "task": uuid4(), "points": value, "day": day},
        )


async def test_ranking_caps_each_day_and_erasure(session: AsyncSession) -> None:
    service = GuildService(SqlGuildRepository(session))
    steady, inflated = UsuarioId(uuid4()), UsuarioId(uuid4())
    suffix = uuid4().hex[:8]
    first = await service.choose_nickname(steady, f"ana_{suffix}", NOW)
    assert first.status is NicknameStatus.SAVED
    taken = await service.choose_nickname(inflated, f"ANA_{suffix}", NOW)
    assert taken.status is NicknameStatus.TAKEN
    assert taken.suggestion is not None
    await service.choose_nickname(inflated, f"bia_{suffix}", NOW)

    guild = await service.create(steady, "Firmes", NOW)
    assert guild is not None
    assert (await service.join(inflated, guild.code, NOW)).status is JoinStatus.JOINED

    for day in ("2027-01-09", "2027-01-10"):
        await _points(session, steady, day, [5, 5])
    await _points(session, inflated, "2027-01-10", [5] * 12)
    await _points(session, inflated, "2027-01-03", [5, 5])  # fora dos 7 dias

    found = await service.ranking_by_token(guild.token, NOW)
    assert found is not None
    assert [(item.nickname, item.days_on_goal, item.percent) for item in found.entries] == [
        (f"ana_{suffix}", 2, 29),
        (f"bia_{suffix}", 1, 14),
    ]

    await ApagadorGuildasSQL(session).apagar(TitularDados(steady, None, None))
    left = await service.ranking_by_token(guild.token, NOW)
    assert left is not None
    assert [item.nickname for item in left.entries] == [f"bia_{suffix}"]
    assert await service.nickname_of(steady) is None

    await service.leave(inflated, guild)
    assert await service.ranking_by_token(guild.token, NOW) is None
