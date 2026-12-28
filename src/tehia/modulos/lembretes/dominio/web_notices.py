"""Quando avisar no WhatsApp sobre tarefas criadas na web (regras puras)."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final
from uuid import UUID
from zoneinfo import ZoneInfo

SUMMARY_PAUSE: Final = timedelta(minutes=10)
"""Espera sem tarefa nova antes do resumo."""
SUMMARY_MAX_WAIT: Final = timedelta(minutes=30)
"""Teto desde a primeira tarefa do lote."""
SUMMARY_MAX_AGE: Final = timedelta(hours=24)
"""Tarefa mais antiga que isto não entra em resumo (evita rajada após queda ou pausa)."""
SUMMARIES_PER_DAY: Final = 3
SUMMARY_ITEMS: Final = 5
REMINDER_GROUPING: Final = timedelta(minutes=5)
REMINDER_MAX_DELAY: Final = timedelta(minutes=30)
QUIET_FROM_HOUR: Final = 21
QUIET_UNTIL_HOUR: Final = 8


@dataclass(frozen=True, slots=True)
class PendingTask:
    id: UUID
    text: str
    created_at: datetime
    due: datetime | None


def summary_is_due(batch: Sequence[PendingTask], now: datetime) -> bool:
    if not batch:
        return False
    created = [task.created_at for task in batch]
    return now - max(created) >= SUMMARY_PAUSE or now - min(created) >= SUMMARY_MAX_WAIT


def in_quiet_hours(now: datetime, timezone: str) -> bool:
    """Das 21h às 8h no fuso da conta. Vale só para o resumo."""
    hour = now.astimezone(ZoneInfo(timezone)).hour
    return hour >= QUIET_FROM_HOUR or hour < QUIET_UNTIL_HOUR


def group_due(tasks: Sequence[PendingTask], now: datetime) -> list[list[PendingTask]]:
    """Um grupo por envio: o que vence até 5 min depois da primeira tarefa vencida.

    Vencida há mais de 30 min não entra em grupo nenhum.
    """
    timed = sorted(
        (
            (task.due, task)
            for task in tasks
            if task.due is not None and task.due >= now - REMINDER_MAX_DELAY
        ),
        key=lambda pair: pair[0],
    )
    groups: list[list[PendingTask]] = []
    while timed and timed[0][0] <= now:
        limit = timed[0][0] + REMINDER_GROUPING
        groups.append([task for due, task in timed if due <= limit])
        timed = [pair for pair in timed if pair[0] > limit]
    return groups


def time_label(due: datetime, now: datetime, timezone: str) -> str:
    """``14:00``; com o dia quando não é hoje."""
    zone = ZoneInfo(timezone)
    local = due.astimezone(zone)
    if local.date() == now.astimezone(zone).date():
        return f"{local:%H:%M}"
    return f"{local:%d/%m %H:%M}"
