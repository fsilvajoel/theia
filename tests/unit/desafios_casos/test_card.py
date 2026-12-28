"""Prazo, autorização e acesso do cartão."""

from datetime import UTC, datetime

from tests.fakes.challenge_scenario import NOW, Scenario, at_day

from tehia.modulos.desafios.casos_de_uso.card import CardState, ChallengeCards
from tehia.modulos.desafios.casos_de_uso.participate import JoinStatus
from tehia.modulos.desafios.dominio.challenge import ChallengeId
from tehia.shared.ids import UsuarioId

# Desafio de 7 dias desde 10/01: o cartão sai em 18/01.
READY = at_day(9)


async def _state(
    scenario: Scenario, user_id: UsuarioId, challenge_id: ChallengeId, now: datetime = READY
) -> CardState:
    cards = ChallengeCards(scenario.repository, scenario.active, None)
    state = await cards.state(user_id, challenge_id, now, show_points=False, show_nickname=False)
    assert state is not None
    return state


async def test_deadline_is_the_latest_of_both_calendars() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    rui = await scenario.enter(challenge.id, "rui", "Europe/Lisbon")
    bia = await scenario.enter(challenge.id, "bia", "America/Los_Angeles")
    # 18/01 em Lisboa, 17/01 em São Paulo e em Los Angeles.
    early = datetime(2027, 1, 18, 1, tzinfo=UTC)
    # 18/01 em São Paulo, 17/01 em Los Angeles.
    later = datetime(2027, 1, 18, 5, tzinfo=UTC)

    assert (await _state(scenario, rui, challenge.id, early)).content is None
    assert (await _state(scenario, ana, challenge.id, later)).content is not None
    assert (await _state(scenario, rui, challenge.id, later)).content is not None
    assert (await _state(scenario, bia, challenge.id, later)).content is None
    assert str((await _state(scenario, bia, challenge.id, later)).available_from) == "2027-01-18"


async def test_never_released_challenge_has_no_card() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    await scenario.create(ana)
    pending = await scenario.create(ana)

    assert (await _state(scenario, ana, pending.id, at_day(60))).content is None


async def test_only_members_read_or_authorize() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    outsider = scenario.person("eva")
    cards = ChallengeCards(scenario.repository, scenario.active, None)

    state = await cards.state(outsider, challenge.id, READY, show_points=True, show_nickname=True)
    assert state is None
    assert not await cards.authorize(outsider, challenge.id, True)


async def test_authorization_is_undone_by_leaving_and_not_inherited() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    leo = await scenario.enter(challenge.id, "leo")
    cards = ChallengeCards(scenario.repository, scenario.active, None)
    assert await cards.authorize(leo, challenge.id, True)

    seen = (await _state(scenario, ana, challenge.id)).content
    assert seen is not None
    assert seen.nicknames == ("leo",)

    await scenario.participation.leave(leo, challenge.id, NOW)
    assert await scenario.join(leo, challenge.id) is JoinStatus.JOINED
    assert not (await _state(scenario, leo, challenge.id)).authorized

    assert await cards.authorize(leo, challenge.id, True)
    repeated = await scenario.manage.repeat(ana, challenge.id, at_day(9).date(), at_day(9))
    next_id = (await scenario.stored(challenge.id)).next_id
    assert next_id is not None, repeated
    await scenario.release(next_id, at_day(9))
    status, _ = await scenario.participation.join_next(leo, challenge.id, at_day(9))
    assert status is JoinStatus.JOINED
    assert not (await _state(scenario, leo, next_id, at_day(30))).authorized
