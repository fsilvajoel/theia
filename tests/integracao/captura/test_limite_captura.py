"""Teto de pendentes e limpeza do texto nas tarefas que chegam pelo WhatsApp."""

from collections.abc import AsyncIterator
from dataclasses import replace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.apps.worker.interpreter import Interpreter
from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.captura.fluxos.captura import FluxoCaptura
from tehia.modulos.captura.tarefa.casos_de_uso.actions import TaskActions
from tehia.modulos.captura.tarefa.dominio.criacao import MAX_PENDING_TASKS
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.captura.tarefa.infra.undo import UndoJournalSQL
from tehia.modulos.conversa.app.interpreter import Action, Snapshot, Verb
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok
from tests.fakes.captura import FakeExtrator
from tests.integracao.conversa_conjunto.test_conjunto import database_url
from tests.unit.captura.support import AGORA, actions_of, build_context, sent_keys

pytestmark = pytest.mark.integracao

MESSAGE = MensagemRecebida(
    canal="whatsapp",
    id_externo="m1",
    remetente="destino-de-teste",
    tipo="texto",
    texto="anota para mim",
    encaminhada=False,
    recebida_em=AGORA.isoformat(),
)


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """Nunca confirma: o banco fica como estava."""
    engine = criar_engine(
        Settings(
            DATABASE_URL=database_url(),
            EVOLUTION_API_KEY="x",
            WEBHOOK_APIKEY="x",
            CHAVE_MESTRA="x",
        )
    )
    async with AsyncSession(engine) as opened:
        yield opened
        await opened.rollback()
    await engine.dispose()


async def _user(tasks: RepositorioTarefasSQL, pending: int) -> UsuarioId:
    user = UsuarioId(uuid4())
    if pending:
        await tasks.criar(user, [NovaTarefa("velha", Origem.TEXTO, 1, None)] * pending, AGORA)
    return user


async def _capture(session: AsyncSession, user: UsuarioId, *texts: str) -> list[str]:
    """Captura direta, como no WhatsApp; devolve as chaves das respostas."""
    tasks = RepositorioTarefasSQL(session)
    extracted = [TarefaExtraida(descricao=t, quando=None, peso=1) for t in texts]
    flow = FluxoCaptura(
        FakeExtrator(Ok(extracted)),
        tasks,
        actions=TaskActions(tasks, UndoJournalSQL(session)),
    )
    context = build_context()
    context = replace(context, usuario=replace(context.usuario, id=user))
    return sent_keys(actions_of(await flow.iniciar(MESSAGE, context)))


async def test_full_list_keeps_nothing(session: AsyncSession) -> None:
    tasks = RepositorioTarefasSQL(session)
    user = await _user(tasks, MAX_PENDING_TASKS)

    assert await _capture(session, user, "Comprar pão") == ["captura.lista_cheia"]
    assert await tasks.pending_count(user) == MAX_PENDING_TASKS


async def test_only_what_fits_is_kept(session: AsyncSession) -> None:
    tasks = RepositorioTarefasSQL(session)
    user = await _user(tasks, MAX_PENDING_TASKS - 1)

    keys = await _capture(session, user, "Comprar pão", "Ligar para a Ana")

    assert keys == ["captura.anotado", "captura.lista_cheia_parte"]
    texts = [t.texto for t in await tasks.listar_pendentes(user)]
    assert len(texts) == MAX_PENDING_TASKS
    assert "Comprar pão" in texts
    assert "Ligar para a Ana" not in texts


async def test_unstorable_text_is_dropped(session: AsyncSession) -> None:
    tasks = RepositorioTarefasSQL(session)
    user = await _user(tasks, 0)

    assert await _capture(session, user, "a\x00b") == ["captura.nao_entendi"]
    assert await tasks.pending_count(user) == 0


async def test_interpreter_follows_the_same_limit(session: AsyncSession) -> None:
    """Quando o interpretador é quem cria, o teto e a limpeza são os mesmos."""
    tasks = RepositorioTarefasSQL(session)
    user = await _user(tasks, MAX_PENDING_TASKS - 1)
    # Criar só usa o repositório e o diário de desfazer.
    interpreter = Interpreter(
        tasks=tasks,
        reminders=Mock(),
        actions=TaskActions(tasks, UndoJournalSQL(session)),
        events=Mock(),
        calls=Mock(),
        config=Mock(),
        close_questions=Mock(),
        done_flow=Mock(),
        remove_flow=Mock(),
        undo_flow=Mock(),
        list_flow=Mock(),
        help_flow=Mock(),
        capture_flow=Mock(),
    )
    context = build_context()
    context = replace(context, usuario=replace(context.usuario, id=user))
    wanted = [Action(verb=Verb.CREATE, description=d) for d in ("a\x00b", "Comprar pão", "Regar")]

    async def create() -> list[str]:
        done = await interpreter.apply(wanted, "anota", MESSAGE, Snapshot(pending=()), context)
        assert done is not None
        return sent_keys(done)

    assert await create() == ["captura.anotado", "captura.lista_cheia_parte"]
    assert await create() == ["captura.lista_cheia"]
    assert await tasks.pending_count(user) == MAX_PENDING_TASKS
