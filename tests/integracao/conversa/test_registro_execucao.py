from collections.abc import AsyncIterator
from datetime import UTC, datetime

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.conversa.app.infra.registro_execucao import (
    AcaoExecutadaModelo,
    RegistroExecucaoSQL,
)
from tehia.modulos.conversa.app.providers.registro_execucao import RegistroExecucao
from tehia.settings import Settings
from tests.fakes.registro_execucao import FakeRegistroExecucao

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 11, 12, 0, 0, tzinfo=UTC)


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


@pytest.fixture(params=["fake", "sql"], ids=["fake", "sql"])
async def registro(
    request: pytest.FixtureRequest,
) -> AsyncIterator[RegistroExecucao]:
    if request.param == "fake":
        yield FakeRegistroExecucao()
        return

    engine = criar_engine(_settings())
    fabrica = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with fabrica() as sessao:
        await sessao.execute(delete(AcaoExecutadaModelo))
        await sessao.commit()
        yield RegistroExecucaoSQL(sessao)
        await sessao.execute(delete(AcaoExecutadaModelo))
        await sessao.commit()
    await engine.dispose()


@pytest.mark.asyncio
async def test_marcar_chave_nova_devolve_true_e_a_mesma_chave_devolve_false(
    registro: RegistroExecucao,
) -> None:
    assert await registro.marcar("entrada-1:0", AGORA) is True
    assert await registro.marcar("entrada-1:0", AGORA) is False
    assert await registro.marcar("entrada-1:0", AGORA) is False


@pytest.mark.asyncio
async def test_marcar_chaves_diferentes_devolve_true_para_cada_uma(
    registro: RegistroExecucao,
) -> None:
    assert await registro.marcar("entrada-1:0", AGORA) is True
    assert await registro.marcar("entrada-1:1", AGORA) is True
    assert await registro.marcar("entrada-2:0", AGORA) is True


@pytest.mark.asyncio
async def test_desmarcar_permite_marcar_a_mesma_chave_de_novo(
    registro: RegistroExecucao,
) -> None:
    assert await registro.marcar("entrada-1:0", AGORA) is True
    await registro.desmarcar("entrada-1:0")
    assert await registro.marcar("entrada-1:0", AGORA) is True
    assert await registro.marcar("entrada-1:0", AGORA) is False


@pytest.mark.asyncio
async def test_desmarcar_duas_vezes_nao_levanta_erro(registro: RegistroExecucao) -> None:
    assert await registro.marcar("entrada-1:0", AGORA) is True

    await registro.desmarcar("entrada-1:0")
    await registro.desmarcar("entrada-1:0")
    await registro.desmarcar("chave-que-nunca-existiu")

    assert await registro.marcar("entrada-1:0", AGORA) is True
