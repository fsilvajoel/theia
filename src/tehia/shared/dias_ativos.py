"""Sequência e marcos sobre os dias ativos. Sem I/O."""

from collections.abc import Set as AbstractSet
from datetime import date
from enum import StrEnum
from typing import Final

MILESTONES: Final = (3, 7, 21)


class Celebration(StrEnum):
    NONE = "none"
    SHORT = "short"
    MILESTONE = "milestone"


def current_streak(days: AbstractSet[date], today: date) -> int:
    """Dias seguidos até hoje; um hoje ainda sem atividade não zera a sequência de ontem."""
    raise NotImplementedError


def celebration(total_before: int, total_after: int, *, did_something: bool) -> Celebration:
    """Marco quando o total de dias ativos alcança um marco; curta se algo foi feito."""
    raise NotImplementedError
