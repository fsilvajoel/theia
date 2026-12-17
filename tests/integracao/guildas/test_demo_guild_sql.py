"""Guilda da demonstração no Postgres: sem duplicar, limpa tudo e jobs não enviam aos fictícios.

Faz commit: só roda num banco descartável informado em ``TEHIA_TEST_DATABASE_URL``.
"""

import os
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from tehia.apps.worker.cards_sql import EnrolledSQL
from tehia.apps.worker.checkin import ConvidadosSQL
from tehia.apps.worker.demo_data import build_guild_plan, fictional_ids
from tehia.apps.worker.demo_sql import SqlDemoStore
from tehia.apps.worker.fechamento_sql import ParticipantesSQL
from tehia.apps.worker.turmas import TURMA_ATUAL
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService
from tehia.modulos.guildas.infra.repository import SqlGuildRepository
from tehia.shared.ids import UsuarioId

pytestmark = pytest.mark.integracao

NOW = datetime(2027, 1, 10, 15, 0, tzinfo=UTC)


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    url = os.environ.get("TEHIA_TEST_DATABASE_URL")
    if url is None or make_url(url).database == "tehia":
        pytest.skip("exige um banco descartável em TEHIA_TEST_DATABASE_URL")
    created = create_async_engine(url)
    yield created
    await created.dispose()


async def _count(engine: AsyncEngine, table: str) -> int:
    async with AsyncSession(engine) as session:
        result = await session.execute(text(f"SELECT count(*) FROM {table}"))  # noqa: S608
        return int(result.scalar_one())


async def test_prepare_twice_then_clear_and_jobs_skip_fictional(engine: AsyncEngine) -> None:
    store = SqlDemoStore(engine)
    owner = UsuarioId(uuid4())
    tables = ("usuarios", "apelidos", "guildas", "membros", "pontos_eventos")
    before = [await _count(engine, t) for t in tables]
    plan = build_guild_plan(owner, "America/Sao_Paulo", NOW)

    first = await store.seed_guild(owner, plan)
    second = await store.seed_guild(owner, plan)
    assert (first.code, first.token) == (second.code, second.token)
    async with AsyncSession(engine) as session:
        service = GuildService(SqlGuildRepository(session))
        ranking = await service.ranking_by_token(first.token, NOW)
    assert ranking is not None
    assert len(ranking.entries) == 5
    assert len({e.percent for e in ranking.entries}) > 2

    # Mesmo inscritos na turma, nenhum job enxerga os fictícios.
    fictional = set(fictional_ids(owner))
    async with AsyncSession(engine) as session:
        for member_id in fictional:
            await session.execute(
                text(
                    "INSERT INTO inscricoes_turma (turma_id, usuario_id, inscrito_em) "
                    "VALUES (:turma, :user, :now)"
                ),
                {"turma": TURMA_ATUAL, "user": member_id, "now": NOW},
            )
        await session.commit()
    guests = ConvidadosSQL(engine)
    assert not fictional & {g.id for g in await guests.listar_ativos()}
    for member_id in fictional:
        assert not await guests.continua_ativo(UsuarioId(member_id))
    assert not fictional & {p.id for p in await ParticipantesSQL(engine).listar_ativos()}
    assert not fictional & {p.id for p in await EnrolledSQL(engine, TURMA_ATUAL).listar_ativos()}
    async with AsyncSession(engine) as session:
        await session.execute(
            text("DELETE FROM inscricoes_turma WHERE usuario_id = ANY(:ids)"),
            {"ids": list(fictional)},
        )
        await session.commit()

    assert await store.clear_guild(owner)
    assert not await store.clear_guild(owner)
    assert [await _count(engine, t) for t in tables] == before
