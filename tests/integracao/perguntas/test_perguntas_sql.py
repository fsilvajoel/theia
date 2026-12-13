from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from sqlalchemy import delete
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.perguntas.pergunta.infra.modelo import PerguntaModelo
from tehia.modulos.perguntas.pergunta.infra.repositorio import PerguntasSQL
from tehia.settings import Settings
from tehia.shared.conversa.acoes import ChaveTexto, Perguntar
from tehia.shared.ids import PerguntaId, UsuarioId

pytestmark = pytest.mark.integracao

USUARIO = UsuarioId(UUID(int=300))
AGORA = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


@pytest.fixture
async def sessao() -> AsyncIterator[AsyncSession]:
    engine = criar_engine(_settings())
    fabrica = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with fabrica() as s:
        await s.execute(delete(PerguntaModelo).where(PerguntaModelo.usuario_id == USUARIO))
        await s.commit()
        yield s
        await s.rollback()
        await s.execute(delete(PerguntaModelo).where(PerguntaModelo.usuario_id == USUARIO))
        await s.commit()
    await engine.dispose()


def _pergunta(numero: int, n_opcoes: int) -> Perguntar:
    return Perguntar(
        pergunta_id=PerguntaId(UUID(int=numero)),
        fluxo="onboarding",
        chave=ChaveTexto("onboarding.pergunta"),
        opcoes=tuple(ChaveTexto(f"op{i}") for i in range(n_opcoes)),
        expira_em=AGORA + timedelta(hours=1),
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("n_opcoes", [1, 5])
async def test_banco_recusa_menos_de_2_ou_mais_de_4_opcoes(
    sessao: AsyncSession, n_opcoes: int
) -> None:
    repo = PerguntasSQL(sessao)
    rotulos = tuple(f"R{i}" for i in range(n_opcoes))
    with pytest.raises(DBAPIError):
        await repo.registrar(USUARIO, _pergunta(301, n_opcoes), rotulos, AGORA)


@pytest.mark.asyncio
@pytest.mark.parametrize("n_opcoes", [2, 3, 4])
async def test_aceita_de_2_a_4_opcoes(sessao: AsyncSession, n_opcoes: int) -> None:
    repo = PerguntasSQL(sessao)
    rotulos = tuple(f"R{i}" for i in range(n_opcoes))
    await repo.registrar(USUARIO, _pergunta(310 + n_opcoes, n_opcoes), rotulos, AGORA)
    achada = await repo.por_id(PerguntaId(UUID(int=310 + n_opcoes)))
    assert achada is not None
    assert achada.opcoes == rotulos


@pytest.mark.asyncio
async def test_registrar_mesmo_id_duas_vezes_nao_duplica(sessao: AsyncSession) -> None:
    repo = PerguntasSQL(sessao)
    pergunta = _pergunta(320, 2)
    await repo.registrar(USUARIO, pergunta, ("A", "B"), AGORA)
    await repo.registrar(USUARIO, pergunta, ("A", "B"), AGORA)
    achada = await repo.por_id(pergunta.pergunta_id)
    assert achada is not None
