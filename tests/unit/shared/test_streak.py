"""Sequência única sobre os dias ativos, com coringa semanal e resgate."""

from datetime import date, timedelta

from tehia.shared.streak import Streak, streak_of

# Segunda-feira.
MONDAY = date(2027, 1, 4)


def _days(*offsets: int) -> frozenset[date]:
    return frozenset(MONDAY + timedelta(days=offset) for offset in offsets)


def _streak(active: tuple[int, ...], today: int, heavy: tuple[int, ...] = ()) -> Streak:
    return streak_of(_days(*active), _days(*heavy), MONDAY + timedelta(days=today))


def test_without_days_there_is_nothing() -> None:
    assert streak_of(frozenset(), frozenset(), MONDAY) == Streak()


def test_today_without_activity_keeps_yesterdays_count() -> None:
    assert _streak((0, 1), today=2).current == 2
    assert _streak((0, 1, 2), today=2).current == 3


def test_joker_holds_the_first_missed_day_of_the_week() -> None:
    streak = _streak((0, 1), today=3)
    assert (streak.current, streak.joker_held, streak.joker_available) == (2, True, False)
    assert _streak((0, 1, 3), today=3).current == 3


def test_second_miss_breaks_and_offers_the_rescue() -> None:
    streak = _streak((0, 1, 3), today=5)
    assert (streak.current, streak.rescuable, streak.joker_held) == (0, 3, False)


def test_heavy_task_on_the_next_day_brings_the_streak_back() -> None:
    streak = _streak((0, 1, 3, 5), today=5, heavy=(5,))
    assert (streak.current, streak.rescued_today, streak.rescuable) == (4, True, 0)
    assert streak.longest == 4


def test_light_task_does_not_rescue_and_the_offer_stays_for_the_day() -> None:
    streak = _streak((0, 1, 3, 5), today=5)
    assert (streak.current, streak.rescuable, streak.rescued_today) == (1, 3, False)
    expired = _streak((0, 1, 3, 5, 6), today=6, heavy=(6,))
    assert (expired.current, expired.rescuable, expired.rescued_today) == (2, 0, False)


def test_rescue_only_once_every_seven_days() -> None:
    # Resgata no dia 5; falha os dias 6 (coringa já usado) e não há novo resgate no dia 7.
    streak = _streak((0, 1, 3, 5), today=7, heavy=(5,))
    assert (streak.current, streak.rescuable) == (0, 0)


def test_joker_returns_on_the_next_week() -> None:
    # Falta a quarta (coringa da semana 1) e a segunda seguinte (coringa da semana 2).
    streak = _streak((0, 1, 3, 4, 5, 6, 8), today=8)
    assert (streak.current, streak.joker_held, streak.rescuable) == (7, True, 0)


def test_future_days_are_ignored() -> None:
    assert _streak((0, 1), today=0).current == 1
