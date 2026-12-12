from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.settings import Settings
from tehia.shared.conversa.acoes import TipoEvento
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.eventos import EventoDominio

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 12, 12, 0, 0, tzinfo=UTC)
USUARIO_1 = UsuarioId(UUID("00000000-0000-0000-0000-000000000001"))


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


@pytest.fixture
async def eventos() -> AsyncIterator[tuple[EventosSQL, AsyncSession]]:
    engine = criar_engine(_settings())
    fabrica = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with fabrica() as sessao:
        await sessao.execute(text("DELETE FROM eventos"))
        await sessao.commit()
        yield EventosSQL(sessao), sessao
    await engine.dispose()


@pytest.mark.asyncio
async def test_registrar_grava_e_le_de_volta(
    eventos: tuple[EventosSQL, AsyncSession],
) -> None:
    registro, sessao = eventos
    await registro.registrar(
        EventoDominio(
            tipo=TipoEvento("mensagem.recebida"),
            usuario_id=USUARIO_1,
            ocorrido_em=AGORA,
            dados={"fluxo": "captura", "etapa": 1, "ativo": True},
        )
    )

    resultado = await sessao.execute(
        text("SELECT tipo, usuario_id, dados, ocorrido_em FROM eventos")
    )
    linhas = resultado.mappings().all()
    assert len(linhas) == 1
    assert linhas[0]["tipo"] == "mensagem.recebida"
    assert linhas[0]["usuario_id"] == USUARIO_1
    assert linhas[0]["dados"] == {"fluxo": "captura", "etapa": 1, "ativo": True}
    assert linhas[0]["ocorrido_em"] == AGORA


@pytest.mark.asyncio
async def test_registrar_sem_usuario_grava_nulo(
    eventos: tuple[EventosSQL, AsyncSession],
) -> None:
    registro, sessao = eventos
    await registro.registrar(
        EventoDominio(
            tipo=TipoEvento("sistema.iniciado"),
            usuario_id=None,
            ocorrido_em=AGORA,
            dados={},
        )
    )

    resultado = await sessao.execute(text("SELECT usuario_id, dados FROM eventos"))
    linhas = resultado.mappings().all()
    assert len(linhas) == 1
    assert linhas[0]["usuario_id"] is None
    assert linhas[0]["dados"] == {}


@pytest.mark.asyncio
async def test_dado_longo_eh_recusado_sem_gravar(
    eventos: tuple[EventosSQL, AsyncSession],
) -> None:
    registro, sessao = eventos
    with pytest.raises(ValueError, match="evento.dado_longo"):
        await registro.registrar(
            EventoDominio(
                tipo=TipoEvento("mensagem.recebida"),
                usuario_id=USUARIO_1,
                ocorrido_em=AGORA,
                dados={"nota": "x" * 65},
            )
        )

    resultado = await sessao.execute(text("SELECT COUNT(*) AS total FROM eventos"))
    assert resultado.mappings().one()["total"] == 0


@pytest.mark.asyncio
async def test_dado_com_64_caracteres_eh_aceito(
    eventos: tuple[EventosSQL, AsyncSession],
) -> None:
    registro, sessao = eventos
    await registro.registrar(
        EventoDominio(
            tipo=TipoEvento("mensagem.recebida"),
            usuario_id=USUARIO_1,
            ocorrido_em=AGORA,
            dados={"nota": "x" * 64},
        )
    )

    resultado = await sessao.execute(text("SELECT dados FROM eventos"))
    assert resultado.mappings().one()["dados"] == {"nota": "x" * 64}
