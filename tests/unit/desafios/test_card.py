"""Conteúdo e texto do cartão: o que entra e o que nunca entra."""

from dataclasses import astuple, replace
from datetime import date, timedelta
from uuid import uuid4

import pytest

from tehia.modulos.desafios.dominio.board import Member
from tehia.modulos.desafios.dominio.card import build_card, card_available_from, card_text
from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId, Topic
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.challenge_card import ChallengeCardContent

FIRST = date(2027, 2, 3)
CHALLENGE = Challenge(
    id=ChallengeId(uuid4()),
    owner_id=UsuarioId(uuid4()),
    topic=Topic.READING,
    duration=21,
    starts_on=FIRST,
    timezone="America/Sao_Paulo",
    capacity=10,
    invite_version=1,
    released=True,
    goal=None,
    next_id=None,
)


def _member(nickname: str, marked: int = 0) -> Member:
    days = frozenset(FIRST + timedelta(days=n) for n in range(marked))
    return Member(
        user_id=UsuarioId(uuid4()),
        nickname=nickname,
        joined_on=FIRST,
        today=FIRST + timedelta(days=30),
        marked=days,
        active=frozenset(),
    )


def _build(
    members: list[Member],
    *,
    challenge: Challenge = CHALLENGE,
    authorized: tuple[int, ...] = (),
    points: bool = False,
    nickname: bool = False,
    site: str | None = None,
) -> ChallengeCardContent:
    """O primeiro de ``members`` é quem lê."""
    return build_card(
        challenge,
        members,
        members[0].user_id,
        {members[index].user_id for index in authorized},
        show_points=points,
        show_nickname=nickname,
        site=site,
    )


GROUP = [_member("Rui", 14), _member("Léo", 5), _member("ana", 3), _member("Érica")]


def test_defaults_show_only_group_information() -> None:
    content = _build(GROUP)

    assert content == ChallengeCardContent(
        title="Leitura · 21 dias",
        period="03/02 a 23/02",
        headline="Juntos somamos 22 dias ativos",
        goal_reached=False,
        nicknames=(),
        my_points=None,
        site=None,
    )
    assert card_text(content) == (
        "Tehia. Leitura · 21 dias. 03/02 a 23/02. Juntos somamos 22 dias ativos."
    )


def test_optional_lines_and_text_match() -> None:
    content = _build(
        GROUP,
        challenge=replace(CHALLENGE, goal=22),
        authorized=(1, 2, 3),
        points=True,
        nickname=True,
        site="tehia.exemplo",
    )

    assert content.goal_reached
    assert content.nicknames == ("ana", "Érica", "Léo", "Rui")
    assert content.my_points == "Marquei 14 de 21 dias"
    assert card_text(content).endswith(
        "Meta batida. Com: ana, Érica, Léo, Rui. Marquei 14 de 21 dias. tehia.exemplo."
    )


def test_my_nickname_needs_the_option_and_not_my_authorization() -> None:
    assert _build(GROUP, authorized=(0,)).nicknames == ()
    assert _build(GROUP, nickname=True).nicknames == ("Rui",)
    assert _build(GROUP, authorized=(1,)).nicknames == ("Léo",)


@pytest.mark.parametrize("goal", [None, 1])
def test_three_people_hide_the_group_number_and_the_goal(goal: int | None) -> None:
    content = _build(GROUP[:3], challenge=replace(CHALLENGE, goal=goal))

    assert content.headline == "Fizemos 21 dias de Leitura"
    assert not content.goal_reached
    assert "Meta" not in card_text(content)


def test_total_counts_departed_days_and_computes_the_goal_of_current_people() -> None:
    # Meta de 4 pessoas em 21 dias: 51.
    short = _build(GROUP, challenge=replace(CHALLENGE, departed_days=28))
    reached = _build(GROUP, challenge=replace(CHALLENGE, departed_days=29))

    assert (short.headline, short.goal_reached) == ("Juntos somamos 50 dias ativos", False)
    assert (reached.headline, reached.goal_reached) == ("Juntos somamos 51 dias ativos", True)


def test_nobody_else_points_or_days_reach_the_card() -> None:
    content = _build(GROUP, authorized=(1,), points=True)

    flat = str(astuple(content))
    assert "Marquei 14" in flat
    assert " 5 " not in flat
    assert "ana" not in flat


def test_available_two_days_after_the_last() -> None:
    assert card_available_from(CHALLENGE) == date(2027, 2, 25)


def test_group_without_days_gets_neutral_headline() -> None:
    content = _build([_member(name) for name in ("Rui", "Léo", "ana", "Érica")])

    assert content.headline == "Nosso desafio de 21 dias de Leitura"
    assert not content.goal_reached
