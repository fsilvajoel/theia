from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.banco.unidade_trabalho import UnidadeTrabalho
from tehia.modulos.conversa.app.executor import ExecutorTransacional
from tehia.modulos.conversa.estado.infra.repositorio import RepositorioEstadoSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.settings import Settings
from tehia.shared.conversa.acoes import Acao, RegistrarEvento, SalvarEstado, TipoEvento
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.ids import UsuarioId
from tests.fakes.pausa import FakePausa
from tests.fakes.perguntas import FakePerguntas

pytestmark = pytest.mark.integracao

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


@dataclass
class Cenario:
    executor: ExecutorTransacional
    unidade: UnidadeTrabalho
    leitura: AsyncSession
    usuario_id: UsuarioId
    contexto: Contexto
    commits: list[int]


async def _contar(leitura: AsyncSession, usuario_id: UsuarioId) -> tuple[int, int]:
    estados = await leitura.execute(
        text("SELECT count(*) FROM estado_conversa WHERE usuario_id = :u"), {"u": usuario_id}
    )
    eventos = await leitura.execute(
        text("SELECT count(*) FROM eventos WHERE usuario_id = :u"), {"u": usuario_id}
    )
    return int(estados.scalar_one()), int(eventos.scalar_one())


@pytest.fixture
async def cenario() -> AsyncIterator[Cenario]:
    engine = criar_engine(_settings())
    fabrica = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    usuario_id = UsuarioId(uuid4())
    async with fabrica() as escrita, fabrica() as leitura:
        commits: list[int] = []
        original = escrita.commit

        async def commit_contado() -> None:
            commits.append(1)
            await original()

        escrita.commit = commit_contado  # type: ignore[method-assign]
        executor = ExecutorTransacional(
            RepositorioEstadoSQL(escrita),
            EventosSQL(escrita),
            FakePausa(),
            FakePerguntas(),
            Textos.carregar(),
        )
        contexto = Contexto(
            usuario=UsuarioContexto(
                id=usuario_id, status="ativo", fuso="America/Sao_Paulo", destino="destino-teste"
            ),
            agora=AGORA,
            id_entrada="entrada-fase1",
            flags={},
        )
        yield Cenario(executor, UnidadeTrabalho(escrita), leitura, usuario_id, contexto, commits)
        await leitura.rollback()
        await escrita.rollback()
        await leitura.execute(
            text("DELETE FROM estado_conversa WHERE usuario_id = :u"), {"u": usuario_id}
        )
        await leitura.execute(text("DELETE FROM eventos WHERE usuario_id = :u"), {"u": usuario_id})
        await leitura.commit()
    await engine.dispose()


def _acoes(evento_valido: bool) -> list[Acao]:
    dado = "ok" if evento_valido else "x" * 65
    return [
        SalvarEstado(fluxo="captura", passo="passo_1", dados={}),
        RegistrarEvento(TipoEvento("rota.decidida"), {"etapa": dado}),
    ]


async def _fase1_com_uow(cenario: Cenario, acoes: list[Acao]) -> None:
    """Mesmo padrão do ProcessarEntrada: fase 1, commit; rollback se falhar."""
    try:
        await cenario.executor.fase1(cenario.usuario_id, acoes, cenario.contexto)
        await cenario.unidade.commit()
    except Exception:
        await cenario.unidade.rollback()
        raise


@pytest.mark.asyncio
async def test_fase1_com_falha_no_meio_nao_persiste_estado_nem_evento(cenario: Cenario) -> None:
    with pytest.raises(ValueError, match="evento.dado_longo"):
        await _fase1_com_uow(cenario, _acoes(evento_valido=False))

    assert await _contar(cenario.leitura, cenario.usuario_id) == (0, 0)
    assert cenario.commits == []


@pytest.mark.asyncio
async def test_fase1_com_sucesso_persiste_tudo_em_um_unico_commit(cenario: Cenario) -> None:
    await cenario.executor.fase1(cenario.usuario_id, _acoes(evento_valido=True), cenario.contexto)
    assert cenario.commits == []

    await cenario.unidade.commit()

    assert cenario.commits == [1]
    assert await _contar(cenario.leitura, cenario.usuario_id) == (1, 1)
