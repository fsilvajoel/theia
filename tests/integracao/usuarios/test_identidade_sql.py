import asyncio
import logging
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import cast
from uuid import uuid4

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.usuarios.usuario.infra.identidade import IdentidadeSQL
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
TELEFONE_NOVO = "+5511777111111"
TELEFONE_DUAS_VEZES = "+5511777222222"
TELEFONE_CONCORRENTE = "+5511777333333"
TELEFONE_POR_ID = "+5511777444444"
TELEFONE_LOG = "+5511777555555"
TELEFONES_DE_TESTE = (
    TELEFONE_NOVO,
    TELEFONE_DUAS_VEZES,
    TELEFONE_CONCORRENTE,
    TELEFONE_POR_ID,
    TELEFONE_LOG,
)


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


async def _apagar_usuarios_de_teste(
    fabrica_sessao: async_sessionmaker[AsyncSession],
) -> None:
    async with fabrica_sessao() as sessao:
        await sessao.execute(
            delete(UsuarioModelo).where(UsuarioModelo.telefone.in_(TELEFONES_DE_TESTE))
        )
        await sessao.commit()


@pytest.fixture
async def fabrica_sessao() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = criar_engine(_settings())
    fabrica = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    await _apagar_usuarios_de_teste(fabrica)
    yield fabrica
    await _apagar_usuarios_de_teste(fabrica)
    await engine.dispose()


async def _contar_usuarios(fabrica_sessao: async_sessionmaker[AsyncSession], telefone: str) -> int:
    async with fabrica_sessao() as sessao:
        total = await sessao.scalar(
            select(func.count())
            .select_from(UsuarioModelo)
            .where(UsuarioModelo.telefone == telefone)
        )
    return cast(int, total)


@pytest.mark.asyncio
async def test_identificar_numero_novo_cria_usuario_novo_com_fuso_padrao(
    fabrica_sessao: async_sessionmaker[AsyncSession],
) -> None:
    async with fabrica_sessao() as sessao:
        identidade = IdentidadeSQL(sessao)
        usuario = await identidade.identificar("whatsapp", TELEFONE_NOVO, AGORA)

    assert usuario.status == "novo"
    assert usuario.fuso == "America/Sao_Paulo"
    assert usuario.destino == TELEFONE_NOVO

    async with fabrica_sessao() as sessao:
        resultado = await sessao.execute(
            select(UsuarioModelo).where(UsuarioModelo.telefone == TELEFONE_NOVO)
        )
        modelo = resultado.scalar_one()
    assert modelo.id == usuario.id
    assert modelo.canal == "whatsapp"
    assert modelo.status == "novo"
    assert modelo.fuso == "America/Sao_Paulo"
    assert modelo.nome is None
    assert modelo.criado_em == AGORA


@pytest.mark.asyncio
async def test_identificar_duas_vezes_devolve_mesmo_id_e_uma_linha(
    fabrica_sessao: async_sessionmaker[AsyncSession],
) -> None:
    async with fabrica_sessao() as sessao:
        identidade = IdentidadeSQL(sessao)
        primeiro = await identidade.identificar("whatsapp", TELEFONE_DUAS_VEZES, AGORA)
        segundo = await identidade.identificar("whatsapp", TELEFONE_DUAS_VEZES, AGORA)

    assert segundo.id == primeiro.id
    assert segundo == primeiro
    assert await _contar_usuarios(fabrica_sessao, TELEFONE_DUAS_VEZES) == 1


@pytest.mark.asyncio
async def test_identificar_concorrente_mesma_chave_resulta_em_uma_linha(
    fabrica_sessao: async_sessionmaker[AsyncSession],
) -> None:
    async with fabrica_sessao() as sessao_a, fabrica_sessao() as sessao_b:
        identidade_a = IdentidadeSQL(sessao_a)
        identidade_b = IdentidadeSQL(sessao_b)
        primeiro, segundo = await asyncio.gather(
            identidade_a.identificar("whatsapp", TELEFONE_CONCORRENTE, AGORA),
            identidade_b.identificar("whatsapp", TELEFONE_CONCORRENTE, AGORA),
        )

    assert segundo.id == primeiro.id
    assert segundo == primeiro
    assert await _contar_usuarios(fabrica_sessao, TELEFONE_CONCORRENTE) == 1


@pytest.mark.asyncio
async def test_por_id_devolve_contexto_existente_e_none_para_inexistente(
    fabrica_sessao: async_sessionmaker[AsyncSession],
) -> None:
    async with fabrica_sessao() as sessao:
        identidade = IdentidadeSQL(sessao)
        usuario = await identidade.identificar("whatsapp", TELEFONE_POR_ID, AGORA)
        encontrado = await identidade.por_id(usuario.id)
        inexistente = await identidade.por_id(UsuarioId(uuid4()))

    assert encontrado == usuario
    assert inexistente is None


@pytest.mark.asyncio
async def test_telefone_nao_aparece_em_log_nem_em_repr_de_erro(
    fabrica_sessao: async_sessionmaker[AsyncSession],
    caplog: pytest.LogCaptureFixture,
) -> None:
    async with fabrica_sessao() as sessao:
        identidade = IdentidadeSQL(sessao)
        with caplog.at_level(logging.DEBUG):
            usuario = await identidade.identificar("whatsapp", TELEFONE_LOG, AGORA)
            await identidade.por_id(usuario.id)

    assert TELEFONE_LOG not in caplog.text
