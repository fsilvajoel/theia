"""Sequência e marcos sobre os dias ativos. Sem I/O."""

from collections.abc import Set as AbstractSet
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


def celebration(total_before: int, total_after: int, *, did_something: bool) -> Celebration:
    """Marco quando o total de dias ativos alcança um marco; curta se algo foi feito."""
    if any(total_before < milestone <= total_after for milestone in MILESTONES):
        return Celebration.MILESTONE
    return Celebration.SHORT if did_something else Celebration.NONE
