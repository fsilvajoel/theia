"""Turmas contra Postgres real: seed da turma 1, fila, concorrência e exclusão."""

import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.turmas.casos_de_uso.inscrever import InscreverIn, InscreverNaTurmaCasoDeUso
from tehia.modulos.turmas.dominio.turma import Inscrito, NaFila, SituacaoInscricao, TurmaId
from tehia.modulos.turmas.infra.exclusao import ApagadorTurmasSQL
from tehia.modulos.turmas.infra.modelo import FilaEsperaModelo, InscricaoModelo, TurmaModelo
from tehia.modulos.turmas.infra.repositorio import RepositorioTurmasSqlAlchemy
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.exclusao import TitularDados
from tehia.shared.resultado import Ok
from tests.fakes.fake_relogio import FakeRelogio

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)
TURMA = TurmaId(900)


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
    async with AsyncSession(engine) as s:
        s.add(TurmaModelo(id=TURMA, inicio=date(2027, 1, 2), vagas=1, limite_onboarding_dia=30))
        await s.commit()
    yield engine
    async with AsyncSession(engine) as s:
        await s.execute(delete(InscricaoModelo).where(InscricaoModelo.turma_id == TURMA))
        await s.execute(delete(FilaEsperaModelo).where(FilaEsperaModelo.turma_id == TURMA))
        await s.execute(delete(TurmaModelo).where(TurmaModelo.id == TURMA))
        await s.commit()
    await engine.dispose()


async def _inscrever(engine: AsyncEngine, usuario: UsuarioId) -> SituacaoInscricao:
    async with AsyncSession(engine) as s:
        caso = InscreverNaTurmaCasoDeUso(RepositorioTurmasSqlAlchemy(s), FakeRelogio(AGORA))
        resultado = await caso.executar(InscreverIn(TURMA, usuario))
        assert isinstance(resultado, Ok)
        await s.commit()
    return resultado.valor


async def test_turma_1_vem_da_migracao(engine: AsyncEngine) -> None:
    async with AsyncSession(engine) as s:
        turma = (await s.execute(select(TurmaModelo).where(TurmaModelo.id == 1))).scalar_one()
    assert (turma.inicio, turma.vagas, turma.limite_onboarding_dia) == (date(2027, 1, 2), 150, 30)


async def test_disputa_pela_ultima_vaga_nao_estoura(engine: AsyncEngine) -> None:
    usuarios = [UsuarioId(uuid4()) for _ in range(5)]
    situacoes = await asyncio.gather(*(_inscrever(engine, u) for u in usuarios))
    assert situacoes.count(Inscrito()) == 1
    posicoes = sorted(s.posicao for s in situacoes if isinstance(s, NaFila))
    assert posicoes == [1, 2, 3, 4]
    repetidas = await asyncio.gather(*(_inscrever(engine, u) for u in usuarios))
    assert repetidas == situacoes


async def test_conta_so_as_inscricoes_do_intervalo(engine: AsyncEngine) -> None:
    await _inscrever(engine, UsuarioId(uuid4()))
    hora = timedelta(hours=1)
    async with AsyncSession(engine) as s:
        repositorio = RepositorioTurmasSqlAlchemy(s)
        assert await repositorio.inscritos_entre(TURMA, AGORA, AGORA + hora) == 1
        assert await repositorio.inscritos_entre(TURMA, AGORA - hora, AGORA) == 0


async def test_apagar_remove_inscricao_e_lugar_na_fila(engine: AsyncEngine) -> None:
    inscrito, na_fila, ultimo = (UsuarioId(uuid4()) for _ in range(3))
    for usuario in (inscrito, na_fila, ultimo):
        await _inscrever(engine, usuario)
    async with AsyncSession(engine) as s:
        for usuario in (inscrito, na_fila):
            await ApagadorTurmasSQL(s).apagar(TitularDados(usuario, None, None))
        await s.commit()
    assert await _inscrever(engine, ultimo) == NaFila(1)
    async with AsyncSession(engine) as s:
        assert await RepositorioTurmasSqlAlchemy(s).total_inscritos(TURMA) == 0
