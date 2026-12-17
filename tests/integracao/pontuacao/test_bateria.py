"""Bateria do dia contra Postgres real: consentimento e gravação no dia."""

from collections.abc import AsyncIterator
from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.pontuacao.casos_de_uso.bateria import (
    ApagarBateriaEncerradaCasoDeUso,
    BateriaCasoDeUso,
)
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


async def _com_bateria(sessao: AsyncSession) -> int:
    consulta = select(func.count()).select_from(DiaModelo).where(DiaModelo.bateria.is_not(None))
    return (await sessao.execute(consulta)).scalar_one()


async def test_apagamento_no_marco_antes_depois_e_repetido(engine: AsyncEngine) -> None:
    async with AsyncSession(engine) as s:
        repositorio = RepositorioBateriaSqlAlchemy(s)
        await repositorio.registrar_bateria(USUARIO, HOJE, Bateria.CHEIA, 11)
        await s.commit()
        apagar = ApagarBateriaEncerradaCasoDeUso(repositorio, EventosSQL(s))
        # Na véspera nada muda.
        assert await apagar.executar("2026-12-18", AGORA) == 0
        assert await _com_bateria(s) >= 1
        assert await apagar.executar("2026-12-17", AGORA) >= 1
        await s.commit()
        assert await _com_bateria(s) == 0
        assert await apagar.executar("2026-12-17", AGORA) == 0
        await s.commit()
        dia = await RepositorioDiasSqlAlchemy(s).por_dia(USUARIO, HOJE)
        assert dia is not None
        assert dia.meta == 11


async def _exportar(sessao: AsyncSession) -> str:
    """Tudo o que um export ou uma cópia de recuperação levaria da pessoa e do job."""
    consulta = text(
        "SELECT row_to_json(d)::text FROM dias d WHERE usuario_id = :u "
        "UNION ALL SELECT row_to_json(e)::text FROM eventos e "
        "WHERE usuario_id = :u OR tipo = 'bateria.apagada'"
    )
    return " ".join((await sessao.execute(consulta, {"u": USUARIO})).scalars())


async def test_export_e_reprocessamento_nao_trazem_o_valor_de_volta(engine: AsyncEngine) -> None:
    async with AsyncSession(engine) as s:
        repositorio = RepositorioBateriaSqlAlchemy(s)
        dias = RepositorioDiasSqlAlchemy(s)
        await repositorio.salvar_consentimento(USUARIO, ConsentimentoBateria.ACEITO, AGORA)
        await repositorio.registrar_bateria(USUARIO, HOJE, Bateria.BAIXA, 6)
        assert "baixa" in await _exportar(s)

        await ApagarBateriaEncerradaCasoDeUso(repositorio, EventosSQL(s)).executar(
            "2026-12-17", AGORA
        )
        await s.commit()
        # A mesma resposta reprocessada depois do marco não é gravada.
        caso = BateriaCasoDeUso(repositorio, dias)
        assert await caso.registrar(USUARIO, HOJE, Bateria.BAIXA, True, "2026-12-17") is None
        await s.commit()

        assert "baixa" not in await _exportar(s)
