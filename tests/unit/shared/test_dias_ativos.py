"""Testes de sequência e marcos dos dias ativos. Sem I/O."""

from datetime import date, timedelta

from tehia.shared.dias_ativos import (
    Celebration,
    Milestone,
    celebration,
    current_streak,
    longest_streak,
    milestones,
)

HOJE = date(2027, 3, 1)


def test_streak_survives_until_today_ends() -> None:
    """Sequência sobrevive até o fim de hoje; hoje sem atividade não zera a de ontem."""
    assert current_streak({HOJE - timedelta(days=2), HOJE - timedelta(days=1)}, HOJE) == 2
    assert current_streak({HOJE - timedelta(days=1), HOJE}, HOJE) == 2
    assert current_streak({HOJE - timedelta(days=2)}, HOJE) == 0


def test_streak_empty_set() -> None:
    """Conjunto vazio não tem sequência."""
    assert current_streak(set(), HOJE) == 0


def test_streak_ignores_future_day() -> None:
    """Dia futuro é ignorado."""
    assert current_streak({HOJE, HOJE + timedelta(days=1)}, HOJE) == 1


def test_streak_gap_in_sequence() -> None:
    """Buraco na sequência interrompe a contagem no dia anterior ao buraco."""
    assert current_streak({HOJE - timedelta(days=2), HOJE}, HOJE) == 1


def test_streak_month_rollover() -> None:
    """Sequência chega ao primeiro de março contando os dias de fevereiro."""
    primeiro_de_marco = date(2027, 3, 1)
    fevereiro = {date(2027, 2, 26), date(2027, 2, 27), date(2027, 2, 28)}
    assert current_streak(fevereiro, primeiro_de_marco) == 3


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


def test_longest_streak_keeps_the_best_run() -> None:
    """A maior sequência fica mesmo depois de quebrada."""
    best = {HOJE - timedelta(days=offset) for offset in (10, 9, 8, 7)}
    assert longest_streak(set()) == 0
    assert longest_streak({HOJE}) == 1
    assert longest_streak(best | {HOJE - timedelta(days=1), HOJE}) == 4


def test_longest_streak_crosses_months() -> None:
    """Dias seguidos entre fevereiro e março contam juntos."""
    assert longest_streak({date(2027, 2, 27), date(2027, 2, 28), date(2027, 3, 1)}) == 3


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
