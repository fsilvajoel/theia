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
async def test_repetir_toque_1_devolve_none(sessao: AsyncSession) -> None:
    repo = RepositorioTarefasSQL(sessao)
    [tarefa] = await repo.criar(USUARIO, [_nova()], AGORA)
    await repo.registrar_toque(USUARIO, tarefa.id, 1, AGORA)
    assert await repo.registrar_toque(USUARIO, tarefa.id, 1, AGORA + timedelta(minutes=1)) is None


@pytest.mark.asyncio
async def test_toque_2_depois_do_1_devolve_o_texto(sessao: AsyncSession) -> None:
    repo = RepositorioTarefasSQL(sessao)
    [tarefa] = await repo.criar(USUARIO, [_nova()], AGORA)
    await repo.registrar_toque(USUARIO, tarefa.id, 1, AGORA)
    texto = await repo.registrar_toque(USUARIO, tarefa.id, 2, AGORA + timedelta(minutes=1))
    assert texto == "comprar pao"


@pytest.mark.asyncio
async def test_toque_de_tarefa_feita_devolve_none(sessao: AsyncSession) -> None:
    repo = RepositorioTarefasSQL(sessao)
    [tarefa] = await repo.criar(USUARIO, [_nova()], AGORA)
    await repo.concluir(USUARIO, tarefa.id, AGORA)
    assert await repo.registrar_toque(USUARIO, tarefa.id, 1, AGORA + timedelta(minutes=1)) is None


@pytest.mark.asyncio
async def test_toque_de_outra_pessoa_devolve_none(sessao: AsyncSession) -> None:
    repo = RepositorioTarefasSQL(sessao)
    [tarefa] = await repo.criar(USUARIO, [_nova()], AGORA)
    assert await repo.registrar_toque(OUTRO, tarefa.id, 1, AGORA) is None


@pytest.mark.asyncio
async def test_lembrete_recente_devolve_o_mais_recente_e_ignora_feita(sessao: AsyncSession) -> None:
    repo = RepositorioTarefasSQL(sessao)
    [t1] = await repo.criar(USUARIO, [_nova("uma")], AGORA)
    [t2] = await repo.criar(USUARIO, [_nova("duas")], AGORA)
    await repo.registrar_toque(USUARIO, t1.id, 1, AGORA)
    await repo.registrar_toque(USUARIO, t2.id, 1, AGORA + timedelta(minutes=1))
    await repo.concluir(USUARIO, t1.id, AGORA + timedelta(minutes=2))

    recente = await repo.lembrete_recente(USUARIO)
    assert recente is not None
    assert recente.tarefa_id == t2.id
    assert recente.toque == 1


@pytest.mark.asyncio
async def test_encerrar_toques_faz_toque_3_devolver_none_e_mantem_pendente(
    sessao: AsyncSession,
) -> None:
    repo = RepositorioTarefasSQL(sessao)
    [tarefa] = await repo.criar(USUARIO, [_nova()], AGORA)
    await repo.registrar_toque(USUARIO, tarefa.id, 1, AGORA)
    await repo.registrar_toque(USUARIO, tarefa.id, 2, AGORA + timedelta(minutes=1))
    await repo.encerrar_toques(USUARIO, tarefa.id)

    assert await repo.registrar_toque(USUARIO, tarefa.id, 3, AGORA + timedelta(minutes=2)) is None
    pendentes = await repo.listar_pendentes(USUARIO)
    assert len(pendentes) == 1
    assert pendentes[0].id == tarefa.id


@pytest.mark.asyncio
async def test_concluir_lembrada_repetida_devolve_true_e_fica_feita(
    sessao: AsyncSession,
) -> None:
    repo = RepositorioTarefasSQL(sessao)
    [tarefa] = await repo.criar(USUARIO, [_nova()], AGORA)
    assert await repo.concluir_lembrada(USUARIO, tarefa.id, AGORA) is True
    assert await repo.concluir_lembrada(USUARIO, tarefa.id, AGORA) is True
    pendentes = await repo.listar_pendentes(USUARIO)
    assert pendentes == []
