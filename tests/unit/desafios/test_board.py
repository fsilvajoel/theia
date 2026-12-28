"""Meta, total do grupo e placar."""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date, timedelta
from uuid import UUID, uuid4

import pytest

from tehia.modulos.desafios.dominio.board import (
    BoardRow,
    Member,
    group_goal,
    group_total,
    leaderboard,
)
from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId, Topic
from tehia.shared.ids import UsuarioId

FIRST = date(2027, 1, 4)
YESTERDAY = date(2027, 1, 6)
TODAY = date(2027, 1, 7)
CHALLENGE = Challenge(
    id=ChallengeId(UUID(int=1)),
    owner_id=UsuarioId(UUID(int=2)),
    topic=Topic.READING,
    duration=7,
    starts_on=FIRST,
    timezone="America/Sao_Paulo",
    capacity=10,
    invite_version=1,
    released=True,
    goal=None,
    next_id=None,
)


def _member(
    nickname: str,
    *,
    marked: Sequence[date] = (),
    active: Sequence[date] = (),
    joined_on: date = FIRST,
    today: date = TODAY,
) -> Member:
    return Member(
        user_id=UsuarioId(uuid4()),
        nickname=nickname,
        joined_on=joined_on,
        today=today,
        marked=frozenset(marked),
        active=frozenset(active),
    )


def _idle() -> list[Member]:
    """Três pessoas sem nada, para o total aparecer."""
    return [_member(name) for name in ("x", "y", "z")]


def _with_points(nickname: str, points: int) -> Member:
    return _member(nickname, marked=[FIRST + timedelta(days=n) for n in range(points)])


def _summary(rows: Sequence[BoardRow]) -> list[tuple[str, int, int | None, bool]]:
    return [(row.nickname, row.points, row.position, row.is_me) for row in rows]


@pytest.mark.parametrize(
    ("members", "duration", "goal"),
    [(5, 21, 63), (4, 7, 17), (2, 7, 9), (1, 7, 5), (10, 21, 126)],
)
def test_goal_is_sixty_percent_rounded_up(members: int, duration: int, goal: int) -> None:
    assert group_goal(members, duration) == goal


def test_private_day_of_yesterday_counts_in_total_without_points() -> None:
    ana = _member("ana", active=[YESTERDAY])
    members = [ana, *_idle()]
    assert group_total(CHALLENGE, members) == 1
    (row,) = [r for r in leaderboard(members, ana.user_id) if r.is_me]
    assert row.points == 0


def test_private_day_of_today_waits_until_tomorrow() -> None:
    ana = _member("ana", active=[TODAY])
    idle = _idle()
    assert group_total(CHALLENGE, [ana, *idle]) == 0
    tomorrow = replace(ana, today=TODAY + timedelta(days=1))
    assert group_total(CHALLENGE, [tomorrow, *idle]) == 1


def test_marked_today_counts_at_once_and_only_once() -> None:
    ana = _member("ana", marked=[TODAY], active=[TODAY])
    assert group_total(CHALLENGE, [ana, *_idle()]) == 1


def test_today_is_the_one_of_each_person() -> None:
    """O mesmo dia é "ontem" para quem já virou a data e "hoje" para quem não virou."""
    ahead = _member("ana", active=[TODAY], today=TODAY + timedelta(days=1))
    behind = _member("leo", active=[TODAY])
    assert group_total(CHALLENGE, [ahead, behind, _member("x"), _member("y")]) == 1


def test_days_outside_period_or_before_joining_do_not_add() -> None:
    later = TODAY + timedelta(days=30)
    before = _member(
        "ana", active=[FIRST - timedelta(days=1), CHALLENGE.last_day + timedelta(days=1)]
    )
    late = _member("leo", active=[FIRST, YESTERDAY], joined_on=YESTERDAY)
    before = replace(before, today=later)
    assert group_total(CHALLENGE, [before, late, _member("x"), _member("y")]) == 1


def test_first_and_last_day_add() -> None:
    ana = _member(
        "ana", active=[FIRST, CHALLENGE.last_day], today=CHALLENGE.last_day + timedelta(days=1)
    )
    assert group_total(CHALLENGE, [ana, *_idle()]) == 2


def test_total_is_hidden_with_three_and_shown_with_four() -> None:
    ana = _member("ana", marked=[TODAY])
    assert group_total(CHALLENGE, [ana, _member("leo"), _member("rui")]) is None
    assert group_total(CHALLENGE, [ana, *_idle()]) == 1


def test_board_shows_top_three_and_me_without_position() -> None:
    me = _with_points("eu", 1)
    members = [
        me,
        _with_points("bia", 2),
        _with_points("leo", 3),
        _with_points("ana", 4),
        _with_points("rui", 3),
    ]
    assert _summary(leaderboard(members, me.user_id)) == [
        ("ana", 4, 1, False),
        ("leo", 3, 2, False),
        ("rui", 3, 2, False),
        ("eu", 1, None, True),
    ]


def test_tie_shares_position_and_sorts_by_nickname_ignoring_case() -> None:
    me = _with_points("carla", 2)
    members = [me, _with_points("bruno", 2), _with_points("Ana", 2)]
    assert _summary(leaderboard(members, me.user_id)) == [
        ("Ana", 2, 1, False),
        ("bruno", 2, 1, False),
        ("carla", 2, 1, True),
    ]


def test_position_after_a_tie_skips_the_shared_places() -> None:
    me = _with_points("rui", 1)
    members = [me, _with_points("ana", 3), _with_points("leo", 3)]
    assert [row.position for row in leaderboard(members, me.user_id)] == [1, 1, 3]


def test_board_does_not_repeat_me_inside_the_top_three() -> None:
    me = _with_points("eu", 4)
    members = [me, _with_points("ana", 3), _with_points("leo", 2), _with_points("rui", 1)]
    rows = leaderboard(members, me.user_id)
    assert [row.nickname for row in rows] == ["eu", "ana", "leo"]


def test_tied_for_third_but_listed_fourth_keeps_the_shared_position() -> None:
    members = [_with_points(name, points) for name, points in (("ana", 5), ("bia", 4))]
    members += [_with_points("caio", 3), me := _with_points("duda", 3)]
    assert _summary(leaderboard(members, me.user_id))[-2:] == [
        ("caio", 3, 3, False),
        ("duda", 3, 3, True),
    ]


def test_who_has_no_points_is_only_seen_by_themselves() -> None:
    ana, bia = _with_points("ana", 1), _with_points("bia", 0)
    members = [ana, bia, _with_points("caio", 0)]
    assert _summary(leaderboard(members, ana.user_id)) == [("ana", 1, 1, True)]
    assert _summary(leaderboard(members, bia.user_id)) == [
        ("ana", 1, 1, False),
        ("bia", 0, 2, True),
    ]
