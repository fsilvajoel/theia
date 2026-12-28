"""Núcleo de ações no Postgres: remarcar, remover e desfazer, só da própria pessoa."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.sessao import criar_engine
from tehia.modulos.captura.tarefa.casos_de_uso.actions import TaskActions
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem, StatusTarefa
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.captura.tarefa.infra.undo import UndoJournalSQL
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.task_actions import ActionKind
from tests.integracao.conversa_conjunto.test_conjunto import database_url

pytestmark = pytest.mark.integracao

NOW = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
DUE = NOW + timedelta(days=1)


async def test_reschedule_remove_and_undo() -> None:
    engine = criar_engine(
        Settings(
            DATABASE_URL=database_url(),
            EVOLUTION_API_KEY="x",
            WEBHOOK_APIKEY="x",
            CHAVE_MESTRA="x",
        )
    )
    async with AsyncSession(engine) as session:
        user, other = UsuarioId(uuid4()), UsuarioId(uuid4())
        tasks = RepositorioTarefasSQL(session)
        actions = TaskActions(tasks, UndoJournalSQL(session))
        (first, second) = await tasks.criar(
            user,
            [NovaTarefa("a", Origem.TEXTO, 1, DUE), NovaTarefa("b", Origem.TEXTO, 1, None)],
            NOW,
        )
        assert await actions.remove(other, first.id, NOW) is None
        assert await actions.undo(user, NOW) is None

        assert await tasks.registrar_toque(user, first.id, 1, NOW)
        moved = await actions.reschedule(user, first.id, DUE + timedelta(days=1), NOW)
        assert moved is not None
        assert moved.touch == 1
        # Mesma mensagem: as duas mudanças se desfazem juntas.
        assert await actions.remove(user, second.id, NOW) is not None

        outcome = await actions.undo(user, NOW + timedelta(minutes=1))
        assert outcome is not None
        assert [i.kind for i in outcome.items] == [ActionKind.RESCHEDULE, ActionKind.REMOVE]
        restored = {t.texto: t for t in await tasks.listar_pendentes(user)}
        assert restored["a"].quando == DUE
        assert restored["b"].status is StatusTarefa.PENDENTE

        await actions.record_created(user, [second.id], NOW)
        assert await actions.undo(user, NOW + timedelta(hours=1)) is None  # venceu
        await session.rollback()
    await engine.dispose()
