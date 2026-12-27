from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem
from tehia.modulos.captura.tarefa.infra.modelo import TarefaModelo
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId

pytestmark = pytest.mark.integracao

USUARIO = UsuarioId(UUID(int=410))
OUTRO = UsuarioId(UUID(int=411))
AGORA = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
QUANDO = datetime(2026, 12, 12, 12, 0, 0, tzinfo=UTC)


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
        ids = [USUARIO, OUTRO]
        await s.execute(delete(TarefaModelo).where(TarefaModelo.usuario_id.in_(ids)))
        await s.commit()
        yield s
        await s.rollback()
        await s.execute(delete(TarefaModelo).where(TarefaModelo.usuario_id.in_(ids)))
        await s.commit()
    await engine.dispose()


def _nova(texto: str = "comprar pao", origem: Origem = Origem.TEXTO, peso: int = 3) -> NovaTarefa:
    return NovaTarefa(texto=texto, origem=origem, peso=peso, quando=QUANDO)


@pytest.mark.asyncio
async def test_toque_1_devolve_o_texto(sessao: AsyncSession) -> None:
    repo = RepositorioTarefasSQL(sessao)
    [tarefa] = await repo.criar(USUARIO, [_nova()], AGORA)
    texto = await repo.registrar_toque(USUARIO, tarefa.id, 1, AGORA)
    assert texto == "comprar pao"


@pytest.mark.asyncio
async def test_toque_2_depois_do_1_devolve_o_texto(sessao: AsyncSession) -> None:
    repo = RepositorioTarefasSQL(sessao)
    [tarefa] = await repo.criar(USUARIO, [_nova()], AGORA)
    await repo.registrar_toque(USUARIO, tarefa.id, 1, AGORA)
    texto = await repo.registrar_toque(USUARIO, tarefa.id, 2, AGORA + timedelta(minutes=1))
    assert texto == "comprar pao"


@pytest.mark.asyncio
@pytest.mark.parametrize("acao_previa", ["repetir_toque_um", "tarefa_ja_feita", "outra_pessoa"])
async def test_toque_ignorado_devolve_none(
    sessao: AsyncSession, acao_previa: str
) -> None:
    repo = RepositorioTarefasSQL(sessao)
    [tarefa] = await repo.criar(USUARIO, [_nova()], AGORA)

    if acao_previa == "repetir_toque_um":
        await repo.registrar_toque(USUARIO, tarefa.id, 1, AGORA)
        quem = USUARIO
    elif acao_previa == "tarefa_ja_feita":
        await repo.concluir(USUARIO, tarefa.id, AGORA)
        quem = USUARIO
    else:
        quem = OUTRO

    assert (
        await repo.registrar_toque(quem, tarefa.id, 1, AGORA + timedelta(minutes=1))
    ) is None
