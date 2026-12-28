"""Troca de apelido no Postgres: atômica, e o conflito não derruba a transação."""

import os
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from tehia.modulos.guildas.infra.repository import SqlGuildRepository
from tehia.shared.ids import UsuarioId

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


async def test_replace_creates_changes_case_and_frees_old_name(session: AsyncSession) -> None:
    repository = SqlGuildRepository(session)
    ana, bia = UsuarioId(uuid4()), UsuarioId(uuid4())
    old, new = f"ana_{uuid4().hex[:8]}", f"nova_{uuid4().hex[:8]}"

    assert await repository.replace_nickname(ana, old, NOW)
    assert await repository.replace_nickname(ana, old.upper(), NOW)
    assert await repository.find_nickname(ana) == old.upper()

    assert await repository.replace_nickname(ana, new, NOW)
    assert await repository.save_nickname(bia, old, NOW)


async def test_replace_taken_name_keeps_both_and_the_transaction(session: AsyncSession) -> None:
    repository = SqlGuildRepository(session)
    ana, bia, caio = (UsuarioId(uuid4()) for _ in range(3))
    first, second = f"ana_{uuid4().hex[:8]}", f"bia_{uuid4().hex[:8]}"
    assert await repository.save_nickname(ana, first, NOW)
    assert await repository.save_nickname(bia, second, NOW)

    assert not await repository.replace_nickname(bia, first.upper(), NOW)
    assert not await repository.replace_nickname(caio, first, NOW)

    assert await repository.find_nickname(ana) == first
    assert await repository.find_nickname(bia) == second
    assert await repository.find_nickname(caio) is None
