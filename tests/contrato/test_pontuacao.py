"""Contrato de conclusão e livro-razão: o mesmo roteiro contra o fake e o Postgres."""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.captura.tarefa.dominio.tarefa import (
    Conclusao,
    NovaTarefa,
    Origem,
    StatusTarefa,
    Tarefa,
    TarefaId,
)
from tehia.modulos.captura.tarefa.infra.modelo import TarefaModelo
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.captura.tarefa.providers.repositorio import AlteracaoPeso, ConclusaoTarefas
from tehia.modulos.pontuacao.dominio.ponto_evento import PontoEvento
from tehia.modulos.pontuacao.infra.modelo import PontoEventoModelo
from tehia.modulos.pontuacao.infra.repositorio import PontuacaoRepositorioSqlAlchemy
from tehia.modulos.pontuacao.providers.progresso import ConsultaProgresso, ProgressoDia
from tehia.modulos.pontuacao.providers.repositorio import PontuacaoRepositorio
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tests.fakes.pontos import FakePontuacao
from tests.fakes.tarefas import FakeTarefas

AGORA = datetime(2026, 12, 11, 19, 0, tzinfo=UTC)
DIA = "2026-12-11"


@dataclass(frozen=True, slots=True)
class Cenario:
    tarefas: AlteracaoPeso
    conclusao: ConclusaoTarefas
    livro: PontuacaoRepositorio
    consulta: ConsultaProgresso
    usuario: UsuarioId
    tarefa: TarefaId


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


@pytest.fixture(params=["fake", pytest.param("sql", marks=pytest.mark.integracao)])
async def cenario(request: pytest.FixtureRequest) -> AsyncIterator[Cenario]:
    usuario = UsuarioId(uuid4())
    nova = NovaTarefa("x", Origem.TEXTO, 1, None)
    if request.param == "fake":
        tarefa = Tarefa(
            TarefaId(uuid4()), usuario, "x", Origem.TEXTO, StatusTarefa.PENDENTE, 1, None, AGORA
        )
        fake = FakeTarefas(tarefa)
        pontos = FakePontuacao()
        yield Cenario(fake, fake, pontos, pontos, usuario, tarefa.id)
        return
    engine = criar_engine(_settings())
    async with AsyncSession(engine, expire_on_commit=False) as sessao:
        repo = RepositorioTarefasSQL(sessao)
        [criada] = await repo.criar(usuario, [nova], AGORA)
        livro = PontuacaoRepositorioSqlAlchemy(sessao)
        yield Cenario(repo, repo, livro, livro, usuario, criada.id)
        # nada foi commitado: o rollback desfaz tudo
        await sessao.rollback()
        await sessao.execute(delete(TarefaModelo).where(TarefaModelo.usuario_id == usuario))
        await sessao.execute(
            delete(PontoEventoModelo).where(PontoEventoModelo.usuario_id == usuario)
        )
        await sessao.commit()
    await engine.dispose()


async def test_conclui_uma_vez_e_so_a_propria(cenario: Cenario) -> None:
    outro = UsuarioId(uuid4())
    assert await cenario.conclusao.concluir(outro, cenario.tarefa, AGORA) is None
    assert await cenario.tarefas.alterar_peso(outro, cenario.tarefa, PesoTarefa.CRITICA) is False
    assert await cenario.tarefas.alterar_peso(cenario.usuario, cenario.tarefa, PesoTarefa.MEDIA)

    primeira = await cenario.conclusao.concluir(cenario.usuario, cenario.tarefa, AGORA)
    segunda = await cenario.conclusao.concluir(cenario.usuario, cenario.tarefa, AGORA)

    assert primeira == Conclusao(PesoTarefa.MEDIA, agora_concluida=True)
    assert segunda == Conclusao(PesoTarefa.MEDIA, agora_concluida=False)


async def test_livro_lanca_uma_vez_por_tarefa(cenario: Cenario) -> None:
    def evento() -> PontoEvento:
        return PontoEvento.criar(cenario.usuario, cenario.tarefa, PesoTarefa.MEDIA, DIA)

    assert await cenario.livro.registrar(evento()) is True
    assert await cenario.livro.registrar(evento()) is False
    assert await cenario.livro.pontos_do_dia(cenario.usuario, DIA) == 3
    assert await cenario.consulta.progresso_do_dia(cenario.usuario, DIA) == ProgressoDia(DIA, 3, 1)
    assert await cenario.consulta.progresso_do_dia(cenario.usuario, "2026-12-12") == ProgressoDia(
        "2026-12-12", 0, 0
    )
