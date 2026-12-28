"""Núcleo de ações sobre tarefas, sem canal e sem IA: remover, remarcar e desfazer.

Recebe a pessoa e dados tipados e devolve o que mudou; cada canal escreve do seu
jeito. O diário de "desfaz" guarda só ids e horários, nunca o texto.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Final, Protocol
from uuid import UUID

from tehia.shared.ids import UsuarioId

UNDO_WINDOW: Final = timedelta(minutes=30)
# "cancela", "e leite" e "sim" só se referem ao que acabou de ser anotado.
RECENT_WINDOW: Final = timedelta(minutes=10)


class ActionKind(StrEnum):
    CREATE = "criar"
    REMOVE = "remover"
    RESCHEDULE = "remarcar"


@dataclass(frozen=True, slots=True)
class ActionEntry:
    kind: ActionKind
    task_id: UUID
    previous_due: datetime | None = None
    previous_touch: int | None = None


@dataclass(frozen=True, slots=True)
class UndoRecord:
    """O que a última mensagem mudou."""

    entries: tuple[ActionEntry, ...]
    created_at: datetime
    expires_at: datetime


class UndoJournalPort(Protocol):
    """Um registro por pessoa; o novo substitui o anterior."""

    async def save(self, user_id: UsuarioId, record: UndoRecord) -> None: ...

    async def get(self, user_id: UsuarioId, now: datetime) -> UndoRecord | None:
        """``None`` se não há ou já venceu."""
        ...

    async def clear(self, user_id: UsuarioId) -> None: ...


@dataclass(frozen=True, slots=True)
class AffectedTask:
    id: UUID
    description: str
    due: datetime | None
    touch: int | None
    """Último toque enviado antes da mudança: diz quais lembretes agendados cancelar."""


@dataclass(frozen=True, slots=True)
class Undone:
    kind: ActionKind
    task: AffectedTask


@dataclass(frozen=True, slots=True)
class UndoOutcome:
    items: tuple[Undone, ...] = ()
    blocked_by_completion: bool = False
    """Algo foi concluído depois: conclusão não se desfaz, e nada é alterado."""


class TaskActionsPort(Protocol):
    async def record_created(
        self, user_id: UsuarioId, task_ids: Sequence[UUID], now: datetime
    ) -> None: ...

    async def remove(self, user_id: UsuarioId, task_id: UUID, now: datetime) -> AffectedTask | None:
        """Só tarefa pendente da própria pessoa."""
        ...

    async def reschedule(
        self, user_id: UsuarioId, task_id: UUID, due: datetime, now: datetime
    ) -> AffectedTask | None:
        """Devolve a tarefa já com o horário novo; os toques recomeçam."""
        ...

    async def last_record(self, user_id: UsuarioId, now: datetime) -> UndoRecord | None: ...

    async def recent_creation(self, user_id: UsuarioId, now: datetime) -> bool: ...

    async def undo(self, user_id: UsuarioId, now: datetime) -> UndoOutcome | None:
        """``None``: não há nada recente para desfazer."""
        ...
