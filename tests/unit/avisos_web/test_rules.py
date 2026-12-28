"""Regras puras dos avisos da web: pausa, teto, silêncio e agrupamento."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from tehia.modulos.lembretes.dominio.web_notices import (
    PendingTask,
    group_due,
    in_quiet_hours,
    summary_is_due,
    time_label,
)

NOW = datetime(2026, 12, 28, 15, 0, tzinfo=UTC)  # 12h em São Paulo
ZONE = "America/Sao_Paulo"


def task(*, created: float = 0, due: float | None = None) -> PendingTask:
    """``created``: minutos atrás; ``due``: minutos à frente."""
    return PendingTask(
        id=uuid4(),
        text="regar",
        created_at=NOW - timedelta(minutes=created),
        due=None if due is None else NOW + timedelta(minutes=due),
    )


def test_summary_waits_ten_quiet_minutes() -> None:
    assert not summary_is_due([], NOW)
    assert not summary_is_due([task(created=20), task(created=9)], NOW)
    assert summary_is_due([task(created=20), task(created=10)], NOW)


def test_summary_does_not_wait_past_thirty_minutes() -> None:
    assert summary_is_due([task(created=30), task(created=1)], NOW)
    assert not summary_is_due([task(created=29), task(created=1)], NOW)


@pytest.mark.parametrize(
    ("local_hour", "local_minute", "quiet"),
    [(20, 59, False), (21, 0, True), (23, 30, True), (7, 59, True), (8, 0, False)],
)
def test_quiet_hours_follow_the_account_zone(
    local_hour: int, local_minute: int, quiet: bool
) -> None:
    instant = datetime(2026, 12, 28, local_hour, local_minute, tzinfo=UTC) + timedelta(hours=3)
    assert in_quiet_hours(instant, ZONE) is quiet


def test_reminders_group_what_is_due_within_five_minutes_of_the_first() -> None:
    first, near, far = task(due=-2), task(due=3), task(due=4)
    assert group_due([far, near, first], NOW) == [[first, near]]


def test_late_reminders_form_separate_groups() -> None:
    old, recent = task(due=-20), task(due=-1)
    assert group_due([recent, old], NOW) == [[old], [recent]]


def test_nothing_is_reminded_before_its_time_or_more_than_thirty_minutes_late() -> None:
    assert group_due([task(due=1), task(due=-31), task()], NOW) == []
    assert len(group_due([task(due=-30)], NOW)) == 1


def test_time_label_shows_the_day_only_when_it_is_not_today() -> None:
    assert time_label(NOW + timedelta(hours=2), NOW, ZONE) == "14:00"
    assert time_label(NOW + timedelta(days=1), NOW, ZONE) == "29/12 12:00"
