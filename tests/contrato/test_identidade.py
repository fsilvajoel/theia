from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import cast
from uuid import uuid4

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.usuarios.usuario.infra.identidade import IdentidadeSQL
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.identidade import IdentidadePort
from tests.fakes.identidade import FakeIdentidade

TELEFONES_DE_TESTE = ("+5511999999999", "+5511888888888")


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


async def _apagar_usuarios_de_teste(sessao: AsyncSession) -> None:
    await sessao.execute(
        delete(UsuarioModelo).where(UsuarioModelo.telefone.in_(TELEFONES_DE_TESTE))
    )
    await sessao.commit()


@pytest.fixture(
    params=[
        pytest.param("fake", id="fake"),
        pytest.param("sql", id="sql", marks=pytest.mark.integracao),
    ]
)
async def identidade(request: pytest.FixtureRequest) -> AsyncIterator[IdentidadePort]:
    parametro = cast(str, request.param)
    if parametro == "fake":
        yield FakeIdentidade()
        return

    engine = criar_engine(_settings())
    fabrica_sessao = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with fabrica_sessao() as sessao:
        await _apagar_usuarios_de_teste(sessao)
        yield IdentidadeSQL(sessao)
        await _apagar_usuarios_de_teste(sessao)
    await engine.dispose()


@pytest.mark.asyncio
async def test_identificar_cria_usuario_novo(identidade: IdentidadePort) -> None:
    agora = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    usuario = await identidade.identificar("whatsapp", "+5511999999999", agora)
    assert usuario.status == "novo"
    assert usuario.destino == "+5511999999999"


@pytest.mark.asyncio
async def test_identificar_duas_vezes_mesmo_canal_e_remetente_devolve_mesmo_id(
    identidade: IdentidadePort,
) -> None:
    agora = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    depois = datetime(2026, 12, 11, 19, 5, 0, tzinfo=UTC)
    primeiro = await identidade.identificar("whatsapp", "+5511999999999", agora)
    segundo = await identidade.identificar("whatsapp", "+5511999999999", depois)
    assert segundo.id == primeiro.id
    assert segundo.status == "novo"
    assert segundo == primeiro


@pytest.mark.asyncio
async def test_identificar_remetente_ou_canal_diferente_devolve_id_diferente(
    identidade: IdentidadePort,
) -> None:
    agora = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    original = await identidade.identificar("whatsapp", "+5511999999999", agora)
    outro_remetente = await identidade.identificar("whatsapp", "+5511888888888", agora)
    outro_canal = await identidade.identificar("whatsapp_oficial", "+5511999999999", agora)
    assert outro_remetente.id != original.id
    assert outro_canal.id != original.id


@pytest.mark.asyncio
async def test_por_id_devolve_usuario_identificado(identidade: IdentidadePort) -> None:
    agora = datetime(2026, 12, 11, 19, 0, 0, tzinfo=UTC)
    usuario = await identidade.identificar("whatsapp", "+5511999999999", agora)
    encontrado = await identidade.por_id(usuario.id)
    assert encontrado == usuario


@pytest.mark.asyncio
async def test_por_id_inexistente_devolve_none(identidade: IdentidadePort) -> None:
    encontrado = await identidade.por_id(UsuarioId(uuid4()))
    assert encontrado is None
