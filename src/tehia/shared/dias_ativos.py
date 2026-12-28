"""Marcos, comemoração e a leitura da sequência sobre os dias ativos."""

from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Final

from tehia.shared.ids import UsuarioId
from tehia.shared.portas.dias_ativos import ActiveDaysPort
from tehia.shared.streak import Streak, streak_of

MILESTONES: Final = (3, 7, 21)


class Celebration(StrEnum):
    NONE = "none"
    SHORT = "short"
    MILESTONE = "milestone"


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
    points: int = 0
    """Pontos de hoje (pesos concluídos); só para a própria pessoa."""
    joker_held: bool = False
    rescued: bool = False
    """A conclusão que gerou este progresso usou o resgate."""
    rescuable: int = 0
    goal: int | None = None
    """Meta diária da pessoa; ``None`` sem meta ou com a função desligada."""


def progress_variant(total: int, streak: int) -> str:
    """Qual frase usar, para nunca dizer "0 dias" a ninguém."""
    if total == 0:
        return "progresso_sem_dias"
    return "progresso" if streak else "progresso_sem_sequencia"


async def load_streak(
    port: ActiveDaysPort, user_id: UsuarioId, days: frozenset[date], today: date
) -> Streak:
    """Sequência da pessoa; ``days`` são os dias ativos que quem chama já leu."""
    return streak_of(days, await port.heavy_days(user_id, today), today)
