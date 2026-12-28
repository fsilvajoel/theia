"""Calendário da sessão."""

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from tests.unit.salas.scenario import FIRST, ZONE, at

from tehia.modulos.salas.dominio.room import (
    SESSION_LENGTH,
    Room,
    RoomChallenge,
    RoomId,
    answer_deadline,
    is_open,
    is_running,
    session_day,
)
from tehia.shared.assuntos import Topic


def room(start: datetime) -> Room:
    return Room(RoomId(uuid4()), uuid4(), start, start + SESSION_LENGTH)


@pytest.mark.parametrize(
    ("now", "released", "expected"),
    [
        (at(23, 59, day=date(2026, 12, 26)), True, False),
        (at(0, day=FIRST), True, True),
        (at(23, 59, day=date(2027, 1, 2)), True, True),
        (at(0, day=date(2027, 1, 3)), True, False),
        (at(10), False, False),
    ],
)
def test_is_running(now: datetime, released: bool, expected: bool) -> None:
    challenge = RoomChallenge(uuid4(), Topic.READING, FIRST, 7, ZONE, released)
    assert is_running(challenge, now.astimezone(UTC)) is expected


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (at(9, 59, 59), False),
        (at(10), True),
        (at(10, 24, 59), True),
        (at(10, 25), False),
    ],
)
def test_is_open(now: datetime, expected: bool) -> None:
    assert is_open(room(at(10)), now) is expected


def test_session_day_is_the_start_day_in_the_person_timezone() -> None:
    late = room(at(23, 50).astimezone(UTC))
    assert session_day(late, ZONE) == date(2026, 12, 28)
    assert session_day(late, "Europe/Lisbon") == date(2026, 12, 29)


def test_answer_deadline_ends_the_day_after_the_end() -> None:
    assert answer_deadline(room(at(10)), ZONE) == at(0, day=date(2026, 12, 30))
    late = room(at(23, 50))
    assert answer_deadline(late, ZONE) == at(0, day=date(2026, 12, 31))
    assert answer_deadline(room(at(10)), "Europe/Lisbon") - at(0, day=date(2026, 12, 30)) == (
        timedelta(hours=-3)
    )
