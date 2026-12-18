"""Fechamento contra Postgres real: persistência, reexecução e concorrência."""

import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, date, datetime, timedelta
from os import environ
from uuid import uuid4

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.worker.fechamento import CalendarioDesafioFixo, FechamentoNoturno
from tehia.apps.worker.fechamento_sql import EscoposSQL, ParticipantesSQL
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem
from tehia.modulos.captura.tarefa.infra.modelo import TarefaModelo
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.pontuacao.infra.modelo import DiaModelo, SequenciaModelo
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio

pytestmark = pytest.mark.integracao

URL = environ.get("DATABASE_URL_TESTE", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia")
FUSO = "America/Sao_Paulo"
CORTE = datetime(2027, 1, 5, 2, 55, tzinfo=UTC)
DIA = date(2027, 1, 4)


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    motor = criar_engine(
        Settings(DATABASE_URL=URL, EVOLUTION_API_KEY="x", WEBHOOK_APIKEY="x", CHAVE_MESTRA="x")
    )
    yield motor
    await motor.dispose()


@pytest.fixture
async def pessoa(engine: AsyncEngine) -> AsyncIterator[tuple[UsuarioId, str]]:
    usuario = UsuarioId(uuid4())
    telefone = f"t{usuario.hex[:14]}"
    async with AsyncSession(engine) as sessao:
        sessao.add(
            UsuarioModelo(
                id=usuario,
                canal="whatsapp",
                telefone=telefone,
                nome="Teste",
                fuso=FUSO,
                status="ativo",
                criado_em=datetime(2026, 12, 1, tzinfo=UTC),
            )
        )
        await RepositorioTarefasSQL(sessao).criar(
            usuario,
            [
                NovaTarefa("sem data", Origem.TEXTO, 1, None),
                NovaTarefa("amanhã", Origem.TEXTO, 1, CORTE + timedelta(hours=12)),
                NovaTarefa("mês que vem", Origem.TEXTO, 1, CORTE + timedelta(days=30)),
            ],
            CORTE - timedelta(hours=3),
        )
        await sessao.commit()
    yield usuario, telefone
    async with AsyncSession(engine) as sessao:
        for modelo, coluna in (
            (TarefaModelo, TarefaModelo.usuario_id),
            (DiaModelo, DiaModelo.usuario_id),
            (SequenciaModelo, SequenciaModelo.usuario_id),
            (UsuarioModelo, UsuarioModelo.id),
        ):
            await sessao.execute(delete(modelo).where(coluna == usuario))
        await sessao.commit()


def _job(engine: AsyncEngine, canal: FakeCanal, agora: datetime) -> FechamentoNoturno:
    relogio = FakeRelogio(agora)
    config = FakeConfiguracao({"fechamento_ativo": "true"})
    return FechamentoNoturno(
        participantes=ParticipantesSQL(engine),
        abrir_escopo=EscoposSQL(engine, relogio),
        calendario=CalendarioDesafioFixo(config),
        canal=canal,
        textos=Textos.carregar(),
        relogio=relogio,
        config=config,
    )


async def test_execucoes_concorrentes_e_repetidas_enviam_um_resumo(
    engine: AsyncEngine, pessoa: tuple[UsuarioId, str]
) -> None:
    usuario, telefone = pessoa
    canal = FakeCanal()

    await asyncio.gather(*(_job(engine, canal, CORTE).executar() for _ in range(3)))
    await _job(engine, canal, CORTE + timedelta(minutes=5)).executar()

    [texto] = [texto for destino, texto in canal.mensagens_enviadas if destino == telefone]
    linhas = texto.split("\n")
    assert len(linhas) == 3
    assert "pontos" in linhas[0]
    assert "sem data" in linhas[1]
    assert "amanhã" in linhas[1]
    assert "mês que vem" not in texto
    assert linhas[2] == "Dia 3 de 21 do desafio."
    async with AsyncSession(engine) as sessao:
        [dia] = (
            await sessao.execute(select(DiaModelo).where(DiaModelo.usuario_id == usuario))
        ).scalars()
        sequencia = await sessao.get(SequenciaModelo, usuario)
    assert dia.dia_local == DIA.isoformat()
    assert dia.fechado_em is not None
    assert dia.resumo_enviado_em is not None
    assert sequencia is not None
    assert sequencia.ultimo_dia == DIA.isoformat()


async def test_pausado_nao_recebe(engine: AsyncEngine, pessoa: tuple[UsuarioId, str]) -> None:
    usuario, telefone = pessoa
    async with AsyncSession(engine) as sessao:
        modelo = await sessao.get(UsuarioModelo, usuario)
        assert modelo is not None
        modelo.status = "pausado"
        await sessao.commit()
    canal = FakeCanal()

    await _job(engine, canal, CORTE).executar()

    assert telefone not in [destino for destino, _ in canal.mensagens_enviadas]
