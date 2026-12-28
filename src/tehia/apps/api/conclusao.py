"""Conclusão de tarefa comum ao Muse e à web."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncEngine

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.lembretes import CompletionProgress
from tehia.shared.portas.relogio import RelogioPort


class CompletionStatus(StrEnum):
    COMPLETED = "completed"
    ALREADY_DONE = "already_done"
    NOT_FOUND = "not_found"
    """Tarefa alheia, inexistente ou descartada: indistinguíveis de propósito."""


@dataclass(frozen=True, slots=True)
class CompletionResult:
    status: CompletionStatus
    progress: CompletionProgress | None = None


async def complete_task(
    engine: AsyncEngine,
    clock: RelogioPort,
    user_id: UsuarioId,
    timezone: str,
    task_id: UUID,
    *,
    source: Literal["muse", "web"],
) -> CompletionResult:
    """Uma transação: trava a pessoa, conclui, pontua e fecha as perguntas do lembrete.

    ``source`` vai no lançamento de pontos, no lugar do id da mensagem.
    """
    raise NotImplementedError
