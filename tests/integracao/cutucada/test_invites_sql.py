"""6.1: unicidade e atribuição de convites no Postgres, e APAGAR dos dois lados."""

import os
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.cutucada.casos_de_uso.invites import InviteService
from tehia.modulos.cutucada.infra.exclusao import ApagadorConvitesSQL
from tehia.modulos.cutucada.infra.repositorio import SqlInviteRepository
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.exclusao import TitularDados

pytestmark = pytest.mark.integracao

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """Nada é commitado: a transação é desfeita no fim."""
    url = os.environ.get(
        "TEHIA_TEST_DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
    )
    engine = criar_engine(
        Settings(DATABASE_URL=url, EVOLUTION_API_KEY="x", WEBHOOK_APIKEY="x", CHAVE_MESTRA="x")
    )
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as opened:
        yield opened
        await opened.rollback()
    await engine.dispose()


async def test_codes_are_unique_and_entry_is_attributed_once(session: AsyncSession) -> None:
    repository = SqlInviteRepository(session)
    service = InviteService(repository)
    inviter, invited, other = UsuarioId(uuid4()), UsuarioId(uuid4()), UsuarioId(uuid4())

    code = await service.get_or_create_code(inviter, NOW)

    assert await service.get_or_create_code(inviter, NOW) == code
    assert not await repository.save_code(other, code, NOW)
    assert await repository.find_owner(code) == inviter
    assert await service.record_entry(invited, code, NOW)
    assert not await service.record_entry(invited, code, NOW)

    await ApagadorConvitesSQL(session).apagar(
        TitularDados(usuario_id=inviter, canal="evolution", telefone="x")
    )

    assert await repository.find_owner(code) is None
    # A atribuição feita por quem apagou também sai.
    assert await repository.record_entry(invited, other, NOW)
