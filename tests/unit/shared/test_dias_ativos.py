"""Testes de sequência e marcos dos dias ativos. Sem I/O."""

from datetime import date, timedelta

from tehia.shared.dias_ativos import (
    Celebration,
    Milestone,
    celebration,
    milestones,
)

HOJE = date(2027, 3, 1)


def test_celebration() -> None:
    """Mesmos valores do Step 1 da Task 5: marco, curta e nada."""
    assert celebration(2, 3, did_something=True) is Celebration.MILESTONE
    assert celebration(3, 3, did_something=True) is Celebration.SHORT
    assert celebration(3, 3, did_something=False) is Celebration.NONE


def test_celebration_milestones_3_7_21() -> None:
    """Cruzar os marcos de 3, 7 e 21 dias ativos é festa de marco."""
    assert celebration(2, 3, did_something=True) is Celebration.MILESTONE
    assert celebration(6, 7, did_something=True) is Celebration.MILESTONE
    assert celebration(20, 21, did_something=True) is Celebration.MILESTONE


def test_celebration_without_crossing_milestone() -> None:
    """Passagem que não cruza marco: curta se fez algo, nada se não fez."""
    assert celebration(4, 6, did_something=False) is Celebration.NONE
    assert celebration(4, 6, did_something=True) is Celebration.SHORT
    assert celebration(7, 7, did_something=True) is Celebration.SHORT
    assert celebration(7, 7, did_something=False) is Celebration.NONE


def test_milestones_are_dated_by_the_nth_active_day() -> None:
    """O marco N é a data do N-ésimo dia ativo, com ou sem intervalos."""
    days = {HOJE - timedelta(days=offset * 2) for offset in range(7)}
    assert milestones(days) == (
        Milestone(3, HOJE - timedelta(days=8)),
        Milestone(7, HOJE),
        Milestone(21, None),
    )


def test_milestones_without_activity() -> None:
    """Sem dia ativo, nenhum marco tem data."""
    assert milestones(set()) == (Milestone(3, None), Milestone(7, None), Milestone(21, None))
