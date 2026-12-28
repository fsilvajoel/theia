"""Núcleo de ações (sem canal e sem IA): criar, remover, remarcar e desfazer.

Não faz commit: a unidade de trabalho de quem chama grava a mudança e o diário juntos.
"""

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from tehia.modulos.captura.tarefa.dominio.tarefa import StatusTarefa, Tarefa, TarefaId
from tehia.modulos.captura.tarefa.providers.repositorio import EditableTasks
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.task_actions import (
    RECENT_WINDOW,
    UNDO_WINDOW,
    ActionEntry,
    ActionKind,
    AffectedTask,
    TaskActionsPort,
    UndoJournalPort,
    Undone,
    UndoOutcome,
    UndoRecord,
)


class TaskActions(TaskActionsPort):
    def __init__(self, tasks: EditableTasks, journal: UndoJournalPort) -> None:
        self._tasks = tasks
        self._journal = journal

    async def _record(
        self, user_id: UsuarioId, entries: Sequence[ActionEntry], now: datetime
    ) -> None:
        """Mudanças da mesma mensagem (mesmo instante) se desfazem juntas."""
        current = await self._journal.get(user_id, now)
        before = current.entries if current is not None and current.created_at == now else ()
        await self._journal.save(user_id, UndoRecord((*before, *entries), now, now + UNDO_WINDOW))

    async def record_created(
        self, user_id: UsuarioId, task_ids: Sequence[UUID], now: datetime
    ) -> None:
        await self._record(
            user_id, [ActionEntry(ActionKind.CREATE, task_id) for task_id in task_ids], now
        )

    async def _pending(self, user_id: UsuarioId, task_id: UUID) -> Tarefa | None:
        task = await self._tasks.por_id(TarefaId(task_id))
        if task is None or task.usuario_id != user_id or task.status is not StatusTarefa.PENDENTE:
            return None
        return task

    async def remove(self, user_id: UsuarioId, task_id: UUID, now: datetime) -> AffectedTask | None:
        task = await self._pending(user_id, task_id)
        if task is None:
            return None
        touch = await self._tasks.reminder_touch(user_id, TarefaId(task_id))
        if not await self._tasks.discard_pending(user_id, TarefaId(task_id)):
            return None
        await self._record(user_id, [ActionEntry(ActionKind.REMOVE, task_id)], now)
        return AffectedTask(task_id, task.texto, task.quando, touch)

    async def reschedule(
        self, user_id: UsuarioId, task_id: UUID, due: datetime, now: datetime
    ) -> AffectedTask | None:
        task = await self._pending(user_id, task_id)
        if task is None:
            return None
        touch = await self._tasks.reminder_touch(user_id, TarefaId(task_id))
        if not await self._tasks.set_due(user_id, TarefaId(task_id), due, None):
            return None
        entry = ActionEntry(ActionKind.RESCHEDULE, task_id, task.quando, touch)
        await self._record(user_id, [entry], now)
        return AffectedTask(task_id, task.texto, due, touch)

    async def last_record(self, user_id: UsuarioId, now: datetime) -> UndoRecord | None:
        return await self._journal.get(user_id, now)

    async def recent_creation(self, user_id: UsuarioId, now: datetime) -> bool:
        record = await self._journal.get(user_id, now)
        return (
            record is not None
            and now - record.created_at <= RECENT_WINDOW
            and any(entry.kind is ActionKind.CREATE for entry in record.entries)
        )

    async def undo(self, user_id: UsuarioId, now: datetime) -> UndoOutcome | None:
        record = await self._journal.get(user_id, now)
        if record is None:
            return None
        await self._journal.clear(user_id)
        if await self._tasks.completed_after(user_id, record.created_at):
            return UndoOutcome(blocked_by_completion=True)
        undone: list[Undone] = []
        for entry in reversed(record.entries):
            item = await self._revert(user_id, entry, now)
            if item is not None:
                undone.append(Undone(entry.kind, item))
        return UndoOutcome(tuple(reversed(undone))) if undone else None

    async def _revert(
        self, user_id: UsuarioId, entry: ActionEntry, now: datetime
    ) -> AffectedTask | None:
        task_id = TarefaId(entry.task_id)
        task = await self._tasks.por_id(task_id)
        if task is None or task.usuario_id != user_id:
            return None
        touch = await self._tasks.reminder_touch(user_id, task_id)
        if entry.kind is ActionKind.CREATE:
            if not await self._tasks.discard_pending(user_id, task_id):
                return None
            return AffectedTask(entry.task_id, task.texto, task.quando, touch)
        if entry.kind is ActionKind.REMOVE:
            if not await self._tasks.restore(user_id, task_id):
                return None
            return AffectedTask(entry.task_id, task.texto, task.quando, touch)
        previous = entry.previous_due
        # Horário que já passou mantém o toque enviado: não recomeça a lembrar.
        kept = entry.previous_touch if previous is None or previous <= now else None
        if not await self._tasks.set_due(user_id, task_id, previous, kept):
            return None
        return AffectedTask(entry.task_id, task.texto, previous, touch)
