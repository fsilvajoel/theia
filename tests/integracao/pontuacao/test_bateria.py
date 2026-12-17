"""Bateria do dia contra Postgres real: consentimento e gravação no dia."""

from collections.abc import AsyncIterator
from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.pontuacao.dominio.bateria import Bateria, ConsentimentoBateria
from tehia.modulos.pontuacao.infra.modelo import ConsentimentoBateriaModelo, DiaModelo
from tehia.modulos.pontuacao.infra.repositorio import (
    RepositorioBateriaSqlAlchemy,
    RepositorioDiasSqlAlchemy,
)
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
HOJE = date(2026, 12, 17)
USUARIO = UsuarioId(uuid4())


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    engine = criar_engine(
        Settings(
            DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
            EVOLUTION_API_KEY="x",
            WEBHOOK_APIKEY="x",
            CHAVE_MESTRA="x",
        )
    )
    yield engine
    async with AsyncSession(engine) as s:
        await s.execute(delete(DiaModelo).where(DiaModelo.usuario_id == USUARIO))
        await s.execute(
            delete(ConsentimentoBateriaModelo).where(
                ConsentimentoBateriaModelo.usuario_id == USUARIO
            )
        )
        await s.commit()
    await engine.dispose()


async def test_consentimento_pedido_uma_vez_e_bateria_no_dia(engine: AsyncEngine) -> None:
    async with AsyncSession(engine) as s:
        repositorio = RepositorioBateriaSqlAlchemy(s)
        assert await repositorio.marcar_consentimento_pedido(USUARIO, AGORA)
        assert not await repositorio.marcar_consentimento_pedido(USUARIO, AGORA)
        await repositorio.salvar_consentimento(USUARIO, ConsentimentoBateria.ACEITO, AGORA)
        assert await repositorio.consentimento(USUARIO) is ConsentimentoBateria.ACEITO
        assert await repositorio.registrar_bateria(USUARIO, HOJE, Bateria.BAIXA, 6) == 6
        # Segunda resposta não troca a meta já definida.
        assert await repositorio.registrar_bateria(USUARIO, HOJE, Bateria.CHEIA, 11) == 6
        await repositorio.apagar_do_usuario(USUARIO)
        await s.commit()
        dia = await RepositorioDiasSqlAlchemy(s).por_dia(USUARIO, HOJE)
        assert dia is not None
        assert dia.meta == 6
