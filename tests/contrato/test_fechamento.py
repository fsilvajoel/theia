"""Contrato dos repositórios de dias e sequências: fake e Postgres."""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from os import environ
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.pontuacao.dominio.dia import Dia
from tehia.modulos.pontuacao.dominio.sequencia import EstadoSequencia, Situacao
from tehia.modulos.pontuacao.infra.repositorio import (
    RepositorioDiasSqlAlchemy,
    RepositorioSequenciasSqlAlchemy,
)
from tehia.modulos.pontuacao.providers.fechamento import RepositorioDias, RepositorioSequencias
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tests.fakes.fechamento import FakeDias, FakeSequencias

AGORA = datetime(2027, 1, 7, 2, 55, tzinfo=UTC)
HOJE = date(2027, 1, 6)
URL = environ.get("DATABASE_URL_TESTE", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia")


@dataclass(frozen=True, slots=True)
class Cenario:
    dias: RepositorioDias
    sequencias: RepositorioSequencias


@pytest.fixture(params=["fake", pytest.param("sql", marks=pytest.mark.integracao)])
async def cenario(request: pytest.FixtureRequest) -> AsyncIterator[Cenario]:
    if request.param == "fake":
        yield Cenario(FakeDias(), FakeSequencias())
        return
    engine = criar_engine(
        Settings(DATABASE_URL=URL, EVOLUTION_API_KEY="x", WEBHOOK_APIKEY="x", CHAVE_MESTRA="x")
    )
    async with AsyncSession(engine, expire_on_commit=False) as sessao:
        yield Cenario(RepositorioDiasSqlAlchemy(sessao), RepositorioSequenciasSqlAlchemy(sessao))
        await sessao.rollback()  # os repositórios só fazem flush
    await engine.dispose()


async def test_meta_vale_ate_o_fechamento_que_e_unico(cenario: Cenario) -> None:
    usuario = UsuarioId(uuid4())
    assert await cenario.dias.por_dia(usuario, HOJE) is None
    assert await cenario.dias.definir_meta(usuario, HOJE, 5)
    assert await cenario.dias.definir_meta(usuario, HOJE, 6)
    assert await cenario.dias.pontos_fechados(usuario, HOJE, HOJE) == []

    await cenario.dias.fechar(Dia(usuario, HOJE, 10, 7, Situacao.NA_META, AGORA))
    await cenario.dias.fechar(Dia(usuario, HOJE, 10, 99, Situacao.CORINGA, AGORA))

    assert await cenario.dias.por_dia(usuario, HOJE) == Dia(
        usuario, HOJE, 6, 7, Situacao.NA_META, AGORA
    )
    assert await cenario.dias.definir_meta(usuario, HOJE, 20) is False
    ontem = HOJE - timedelta(days=1)
    await cenario.dias.fechar(Dia(usuario, ontem, 10, 2, Situacao.SEM_SEQUENCIA, AGORA))
    assert await cenario.dias.pontos_fechados(usuario, ontem, HOJE) == [2, 7]


async def test_resumo_e_reservado_uma_vez_e_pode_ser_liberado(cenario: Cenario) -> None:
    usuario = UsuarioId(uuid4())
    await cenario.dias.fechar(Dia(usuario, HOJE, 10, 7, Situacao.NA_META, AGORA))

    assert await cenario.dias.reservar_resumo(usuario, HOJE, AGORA) is True
    assert await cenario.dias.reservar_resumo(usuario, HOJE, AGORA) is False
    await cenario.dias.liberar_resumo(usuario, HOJE)
    assert await cenario.dias.reservar_resumo(usuario, HOJE, AGORA) is True


async def test_sequencia_vai_e_volta(cenario: Cenario) -> None:
    usuario = UsuarioId(uuid4())
    assert await cenario.sequencias.travar(usuario) == EstadoSequencia()
    estado = EstadoSequencia(2, 5, "2027-W01", HOJE, HOJE - timedelta(days=1), 4, HOJE)

    await cenario.sequencias.salvar(usuario, estado)

    assert await cenario.sequencias.travar(usuario) == estado
