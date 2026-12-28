"""Sessão que nunca confirma: cada teste vê o banco como o achou."""

from collections.abc import AsyncIterator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from tests.integracao.juncao.support import Database
from tests.integracao.web.support import URL


@pytest.fixture
async def db() -> AsyncIterator[Database]:
    engine = create_async_engine(URL)
    async with AsyncSession(engine) as session:
        yield Database(session)
        await session.rollback()
    await engine.dispose()
