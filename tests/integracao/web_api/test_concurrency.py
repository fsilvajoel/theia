"""Pedidos simultâneos da mesma pessoa, em Postgres real."""

import asyncio
import os
from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.configuracao.web import WebConfig
from tehia.apps.api.conclusao import CompletionStatus, complete_task
from tehia.apps.api.web.composicao import web_dependencies
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tests.integracao.muse.test_completion import FUSO, Cenario

pytestmark = pytest.mark.integracao

URL = os.environ.get(
    "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
)
SETTINGS = Settings(DATABASE_URL=URL, EVOLUTION_API_KEY="x", WEBHOOK_APIKEY="x", CHAVE_MESTRA="x")


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    engine = criar_engine(SETTINGS)
    yield engine
    await engine.dispose()


async def test_double_tap_completes_only_once(engine: AsyncEngine) -> None:
    scenario = Cenario(engine)
    person = await scenario.pessoa()
    try:
        for number in range(5):
            task = await scenario.tarefa(person, f"toque duplo {number}")
            results = await asyncio.gather(
                *(
                    complete_task(
                        engine, scenario.relogio, person.user_id, FUSO, task, source="web"
                    )
                    for _ in range(2)
                )
            )
            assert sorted(r.status for r in results) == [
                CompletionStatus.ALREADY_DONE,
                CompletionStatus.COMPLETED,
            ]
    finally:
        await scenario.limpar()


async def test_two_registrations_at_once_do_not_deadlock(engine: AsyncEngine) -> None:
    deps = web_dependencies(SETTINGS, WebConfig("https://x.test", "s" * 32), engine)
    user_id = UsuarioId(uuid4())
    async with engine.begin() as connection:
        await connection.execute(
            text(
                "INSERT INTO usuarios (id, canal, status, criado_em) "
                "VALUES (:user, 'web', 'em_cadastro', now())"
            ),
            {"user": user_id},
        )

    async def register() -> None:
        async with deps.scope() as work:
            assert await work.lock_account_for_write(user_id)
            await asyncio.sleep(0.2)  # os dois já pediram a trava
            await work.access.complete_registration(user_id, deps.clock.agora())

    try:
        await asyncio.gather(register(), register())
    finally:
        async with engine.begin() as connection:
            await connection.execute(
                text("DELETE FROM usuarios WHERE id = :user"), {"user": user_id}
            )


async def test_concurrent_creation_is_counted_in_turn(engine: AsyncEngine) -> None:
    deps = web_dependencies(SETTINGS, WebConfig("https://x.test", "s" * 32), engine)
    scenario = Cenario(engine)
    person = await scenario.pessoa()
    seen: list[int] = []

    async def create() -> None:
        async with deps.scope() as work:
            seen.append(await work.tasks.pending_count(person.user_id))
            await asyncio.sleep(0.1)
            await work.tasks.create(person.user_id, "uma", deps.clock.agora())

    try:
        await asyncio.gather(create(), create(), create())
        assert sorted(seen) == [0, 1, 2]
    finally:
        await scenario.limpar()
