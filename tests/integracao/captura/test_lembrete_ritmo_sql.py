"""Ausências consecutivas no Postgres (colunas 0010/0011), com relógio controlado."""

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


async def test_conta_ausencias_e_para_na_resposta(engine: AsyncEngine) -> None:
    usuario = UsuarioId(uuid4())
    async with AsyncSession(engine) as sessao:
        repo = RepositorioTarefasSQL(sessao)
        antiga, respondida, ignorada, atual = await repo.criar(
            usuario,
            [
                NovaTarefa(texto=t, peso=1, origem=Origem.TEXTO, quando=None)
                for t in ("antiga", "respondida", "ignorada", "atual")
            ],
            AGORA,
        )
        await repo.registrar_toque(usuario, antiga.id, 3, AGORA - timedelta(hours=5))
        await repo.registrar_toque(usuario, respondida.id, 3, AGORA - timedelta(hours=4))
        assert await repo.registrar_resposta(usuario, respondida.id, AGORA - timedelta(hours=4))
        await repo.registrar_toque(usuario, ignorada.id, 1, AGORA - timedelta(hours=2))
        await repo.registrar_toque(usuario, atual.id, 1, AGORA)

        assert await repo.contar_sem_resposta_consecutivas(usuario, atual.id, AGORA) == 1
        # Antes de vencer a espera de 2 h, a ocorrência ainda está aberta.
        antes = AGORA - timedelta(minutes=1)
        assert await repo.contar_sem_resposta_consecutivas(usuario, atual.id, antes) == 0
        await sessao.rollback()
