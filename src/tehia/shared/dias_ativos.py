"""Sequência e marcos sobre os dias ativos. Sem I/O."""

from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum
from typing import Final

MILESTONES: Final = (3, 7, 21)


class Celebration(StrEnum):
    NONE = "none"
    SHORT = "short"
    MILESTONE = "milestone"


def current_streak(days: AbstractSet[date], today: date) -> int:
    """Dias seguidos até hoje; um hoje ainda sem atividade não zera a sequência de ontem."""
    day = today if today in days else today - timedelta(days=1)
    streak = 0
    while day in days:
        streak += 1
        day -= timedelta(days=1)
    return streak


def longest_streak(days: AbstractSet[date]) -> int:
    """A maior quantidade de dias seguidos já alcançada."""
    best = run = 0
    previous: date | None = None
    for day in sorted(days):
        run = run + 1 if previous is not None and day - previous == timedelta(days=1) else 1
        best = max(best, run)
        previous = day
    return best


@dataclass(frozen=True, slots=True)
class Milestone:
    days: int
    reached_on: date | None
    """Data do ``days``-ésimo dia ativo; ``None`` enquanto não alcançado."""


def milestones(active: AbstractSet[date]) -> tuple[Milestone, ...]:
    """Os marcos, em ordem, com a data em que o total de dias ativos alcançou cada um."""
    ordered = sorted(active)
    return tuple(
        Milestone(count, ordered[count - 1] if len(ordered) >= count else None)
        for count in MILESTONES
    )


def celebration(total_before: int, total_after: int, *, did_something: bool) -> Celebration:
    """Marco quando o total de dias ativos alcança um marco; curta se algo foi feito."""
    if any(total_before < milestone <= total_after for milestone in MILESTONES):
        return Celebration.MILESTONE
    return Celebration.SHORT if did_something else Celebration.NONE


@dataclass(frozen=True, slots=True)
class ActiveProgress:
    """O que se mostra no jogo único: total de dias ativos, sequência e comemoração."""

    total: int
    streak: int
    celebration: Celebration = Celebration.NONE


def progress_variant(total: int, streak: int) -> str:
    """Qual frase usar, para nunca dizer "0 dias" a ninguém."""
    if total == 0:
        return "progresso_sem_dias"
    return "progresso" if streak else "progresso_sem_sequencia"
