"""Fases, janela de entrada, janela de marcação e token do convite."""

from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import pytest

from tehia.modulos.desafios.dominio.challenge import (
    Challenge,
    ChallengeId,
    Phase,
    Topic,
    can_mark,
    invite_token,
    local_day,
)
from tehia.shared.ids import UsuarioId

FIRST = date(2027, 1, 4)


def _day(number: int) -> date:
    """Data do dia ``number`` do desafio; 0 é a véspera."""
    return FIRST + timedelta(days=number - 1)


def _challenge(duration: int = 7, *, released: bool = True) -> Challenge:
    return Challenge(
        id=ChallengeId(UUID(int=1)),
        owner_id=UsuarioId(UUID(int=2)),
        topic=Topic.READING,
        duration=duration,
        starts_on=FIRST,
        timezone="America/Sao_Paulo",
        capacity=4,
        invite_version=1,
        released=released,
        goal=None,
        next_id=None,
    )


@pytest.mark.parametrize(
    ("duration", "number", "phase"),
    [
        (7, 0, Phase.UPCOMING),
        (7, 1, Phase.OPEN),
        (7, 3, Phase.OPEN),
        (7, 4, Phase.RUNNING),
        (7, 7, Phase.RUNNING),
        (7, 8, Phase.FINISHED),
        (21, 21, Phase.RUNNING),
        (21, 22, Phase.FINISHED),
    ],
)
def test_phase_at_each_border(duration: int, number: int, phase: Phase) -> None:
    assert _challenge(duration).phase(_day(number)) is phase


@pytest.mark.parametrize("number", [0, 1, 4, 8])
def test_unreleased_challenge_waits_on_any_day(number: int) -> None:
    challenge = _challenge(released=False)
    assert challenge.phase(_day(number)) is Phase.WAITING_RELEASE
    assert not challenge.accepts_entry(_day(number))


@pytest.mark.parametrize(
    ("number", "accepts"), [(-10, True), (0, True), (1, True), (3, True), (4, False)]
)
def test_entry_is_open_until_third_day(number: int, accepts: bool) -> None:
    assert _challenge().accepts_entry(_day(number)) is accepts


@pytest.mark.parametrize(
    ("day", "today", "joined_on", "allowed"),
    [
        pytest.param(5, 5, 1, True, id="hoje"),
        pytest.param(4, 5, 1, True, id="ontem"),
        pytest.param(3, 5, 1, False, id="anteontem"),
        pytest.param(6, 5, 1, False, id="amanha"),
        pytest.param(2, 3, 3, False, id="antes-da-entrada"),
        pytest.param(3, 3, 3, True, id="dia-da-entrada"),
        pytest.param(1, 1, 0, True, id="primeiro-dia"),
        pytest.param(0, 1, 0, False, id="vespera-como-ontem"),
        pytest.param(0, 0, 0, False, id="antes-do-inicio"),
        pytest.param(7, 8, 1, True, id="ultimo-dia-como-ontem"),
        pytest.param(8, 8, 1, False, id="dia-seguinte-ao-fim"),
        pytest.param(7, 9, 1, False, id="ultimo-dia-como-anteontem"),
    ],
)
def test_can_mark_only_today_and_yesterday_inside_period(
    day: int, today: int, joined_on: int, allowed: bool
) -> None:
    assert can_mark(_challenge(), _day(day), _day(today), _day(joined_on)) is allowed


def test_cannot_mark_before_release() -> None:
    assert not can_mark(_challenge(released=False), _day(2), _day(2), _day(1))


def test_invite_token_is_43_chars_and_depends_on_every_input() -> None:
    first, other = ChallengeId(UUID(int=1)), ChallengeId(UUID(int=3))
    token = invite_token("segredo", first, 1)
    assert len(token) == 43
    assert "=" not in token
    assert token == invite_token("segredo", first, 1)
    variants = {
        invite_token("segredo", first, 2),
        invite_token("segredo", other, 1),
        invite_token("outro", first, 1),
    }
    assert len(variants | {token}) == 4


def test_local_day_follows_the_timezone() -> None:
    late = datetime(2027, 1, 12, 2, 30, tzinfo=UTC)
    assert local_day(late, "America/Sao_Paulo") == date(2027, 1, 11)
    assert local_day(late, "Europe/Lisbon") == date(2027, 1, 12)
