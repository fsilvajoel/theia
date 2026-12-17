"""Vagas de recuperação no Postgres (coluna 0012): espaçamento, limite e elegibilidade."""

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    motor = criar_engine(
        Settings(
            DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
            EVOLUTION_API_KEY="x",
            WEBHOOK_APIKEY="x",
            CHAVE_MESTRA="x",
        )
    )
    yield motor
    await motor.dispose()


async def test_vagas_sao_espacadas_e_nao_passam_do_limite(engine: AsyncEngine) -> None:
    usuario = UsuarioId(uuid4())
    espacamento = timedelta(minutes=10)
    limite = AGORA + timedelta(minutes=15)
    async with AsyncSession(engine) as sessao:
        repo = RepositorioTarefasSQL(sessao)
        primeira, segunda, terceira = await repo.criar(
            usuario,
            [
                NovaTarefa(texto=t, peso=1, origem=Origem.TEXTO, quando=None)
                for t in ("primeira", "segunda", "terceira")
            ],
            AGORA,
        )
        vagas = [
            await repo.reservar_recuperacao(usuario, t.id, 1, AGORA, espacamento, limite)
            for t in (primeira, segunda, terceira)
        ]
        assert vagas == [AGORA, AGORA + espacamento, AGORA + 2 * espacamento]
        # A vaga além do limite não foi gravada: com folga maior, a resposta é a mesma.
        folga = AGORA + timedelta(hours=1)
        assert (
            await repo.reservar_recuperacao(usuario, terceira.id, 1, AGORA, espacamento, folga)
            == AGORA + 2 * espacamento
        )

        await repo.registrar_toque(usuario, primeira.id, 1, AGORA)
        assert (
            await repo.reservar_recuperacao(usuario, primeira.id, 1, AGORA, espacamento, folga)
            is None
        )
        await sessao.rollback()
