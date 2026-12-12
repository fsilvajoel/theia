"""Conclusão e pontos contra Postgres real: unidade de trabalho e concorrência."""

import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.captura.tarefa.casos_de_uso.alterar_peso import (
    AlterarPesoCasoDeUso,
    AlterarPesoIn,
)
from tehia.modulos.captura.tarefa.casos_de_uso.concluir_tarefa import (
    TAREFA_NAO_PONTUAVEL,
    ConcluirTarefaCasoDeUso,
    ConcluirTarefaIn,
)
from tehia.modulos.captura.tarefa.dominio.tarefa import (
    NovaTarefa,
    Origem,
    StatusTarefa,
    TarefaId,
)
from tehia.modulos.captura.tarefa.infra.modelo import TarefaModelo
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.pontuacao.casos_de_uso.registrar_pontos import RegistrarPontosCasoDeUso
from tehia.modulos.pontuacao.infra.modelo import PontoEventoModelo
from tehia.modulos.pontuacao.infra.repositorio import PontuacaoRepositorioSqlAlchemy
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pontos import SaldoDia
from tehia.shared.resultado import Err, Ok
from tests.fakes.fake_relogio import FakeRelogio

pytestmark = pytest.mark.integracao

FUSO = "America/Sao_Paulo"
AGORA = datetime(2026, 12, 12, 1, 0, tzinfo=UTC)
DIA = "2026-12-11"
USUARIO = UsuarioId(uuid4())


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    engine = criar_engine(_settings())
    yield engine
    async with AsyncSession(engine) as s:
        await s.execute(delete(TarefaModelo).where(TarefaModelo.usuario_id == USUARIO))
        await s.execute(delete(PontoEventoModelo).where(PontoEventoModelo.usuario_id == USUARIO))
        await s.commit()
    await engine.dispose()


async def _criar(engine: AsyncEngine, peso: int = 1) -> TarefaId:
    async with AsyncSession(engine) as s:
        [tarefa] = await RepositorioTarefasSQL(s).criar(
            USUARIO, [NovaTarefa("x", Origem.TEXTO, peso, None)], AGORA
        )
        await s.commit()
    return tarefa.id


def _caso(sessao: AsyncSession) -> ConcluirTarefaCasoDeUso:
    return ConcluirTarefaCasoDeUso(
        RepositorioTarefasSQL(sessao),
        RegistrarPontosCasoDeUso(PontuacaoRepositorioSqlAlchemy(sessao)),
        FakeRelogio(AGORA),
    )


async def _pontos(engine: AsyncEngine) -> int:
    async with AsyncSession(engine) as s:
        return await PontuacaoRepositorioSqlAlchemy(s).pontos_do_dia(USUARIO, DIA)


async def test_conclui_persiste_e_peso_posterior_nao_reescreve(engine: AsyncEngine) -> None:
    tarefa = await _criar(engine)
    async with AsyncSession(engine) as s:
        alterar = AlterarPesoCasoDeUso(RepositorioTarefasSQL(s))
        assert isinstance(await alterar.executar(AlterarPesoIn(USUARIO, tarefa, 3)), Ok)
        entrada = ConcluirTarefaIn(USUARIO, tarefa, FUSO, "m1")
        assert await _caso(s).executar(entrada) == Ok(SaldoDia(3, True))
        await s.commit()
    async with AsyncSession(engine) as s:
        assert await _caso(s).executar(entrada) == Ok(SaldoDia(3, False))
        alterar = AlterarPesoCasoDeUso(RepositorioTarefasSQL(s))
        assert isinstance(await alterar.executar(AlterarPesoIn(USUARIO, tarefa, 5)), Ok)
        await s.commit()
    async with AsyncSession(engine) as s:
        achada = await RepositorioTarefasSQL(s).por_id(tarefa)
    assert achada is not None
    assert (achada.status, achada.concluida_em) == (StatusTarefa.FEITA, AGORA)
    assert await _pontos(engine) == 3


async def test_rollback_desfaz_conclusao_e_pontos(engine: AsyncEngine) -> None:
    tarefa = await _criar(engine)
    async with AsyncSession(engine) as s:
        assert isinstance(await _caso(s).executar(ConcluirTarefaIn(USUARIO, tarefa, FUSO)), Ok)
        await s.rollback()
    async with AsyncSession(engine) as s:
        achada = await RepositorioTarefasSQL(s).por_id(tarefa)
    assert achada is not None
    assert (achada.status, achada.concluida_em) == (StatusTarefa.PENDENTE, None)
    assert await _pontos(engine) == 0


async def test_dono_errado_e_descartada_nao_pontuam(engine: AsyncEngine) -> None:
    alheia = await _criar(engine)
    removida = await _criar(engine)
    async with AsyncSession(engine) as s:
        assert await RepositorioTarefasSQL(s).marcar_status(
            USUARIO, removida, StatusTarefa.DESCARTADA
        )
        caso = _caso(s)
        outro = ConcluirTarefaIn(UsuarioId(uuid4()), alheia, FUSO)
        assert await caso.executar(outro) == Err(TAREFA_NAO_PONTUAVEL)
        assert await caso.executar(ConcluirTarefaIn(USUARIO, removida, FUSO)) == Err(
            TAREFA_NAO_PONTUAVEL
        )
        await s.commit()
    assert await _pontos(engine) == 0


async def test_conclusoes_concorrentes_lancam_uma_vez(engine: AsyncEngine) -> None:
    tarefa = await _criar(engine, peso=5)

    async def concluir() -> bool:
        async with AsyncSession(engine) as s:
            resultado = await _caso(s).executar(ConcluirTarefaIn(USUARIO, tarefa, FUSO))
            await s.commit()
        assert isinstance(resultado, Ok)
        return resultado.valor.lancamento_novo

    assert sorted(await asyncio.gather(concluir(), concluir())) == [False, True]
    assert await _pontos(engine) == 5
