"""Casos de uso de conduzir: criar, liberar, remover, trocar o link, sair e repetir."""

from datetime import date, timedelta

import pytest
from tests.fakes.challenge_scenario import FIRST, NOW, ZONE, Scenario, at_day

from tehia.modulos.desafios.casos_de_uso.manage import (
    ALREADY_REPEATED,
    INVALID_DURATION,
    INVALID_START,
    NOT_FINISHED,
)
from tehia.modulos.desafios.casos_de_uso.participate import JoinStatus
from tehia.modulos.desafios.dominio.challenge import Phase, Topic
from tehia.shared.resultado import Err, Ok


async def test_first_is_free_and_owner_takes_one_of_four_seats() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    assert (challenge.released, challenge.capacity) == (True, 4)
    assert await scenario.nicknames(challenge.id) == ["ana"]
    for nickname in ("leo", "rui", "bia"):
        await scenario.enter(challenge.id, nickname)
    eva = scenario.person("eva")
    assert await scenario.join(eva, challenge.id) is JoinStatus.FULL


async def test_second_waits_release_and_lets_nobody_in() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    await scenario.create(ana)
    second = await scenario.create(ana)
    assert (second.released, second.capacity) == (False, 4)
    assert second.phase(FIRST) is Phase.WAITING_RELEASE
    leo = scenario.person("leo")
    assert await scenario.join(leo, second.id) is not JoinStatus.JOINED
    assert await scenario.nicknames(second.id) == ["ana"]


async def test_release_opens_ten_seats() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    await scenario.create(ana)
    second = await scenario.create(ana)
    released = await scenario.release(second.id)
    assert (released.released, released.capacity) == (True, 10)
    for number in range(9):
        await scenario.enter(second.id, f"p{number}")
    extra = scenario.person("extra")
    assert await scenario.join(extra, second.id) is JoinStatus.FULL


@pytest.mark.parametrize(("delay", "starts_on"), [(0, date(2027, 1, 13)), (5, date(2027, 1, 15))])
async def test_release_never_starts_in_the_past(delay: int, starts_on: date) -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    await scenario.create(ana)
    second = await scenario.create(ana, date(2027, 1, 13))
    released = await scenario.release(second.id, NOW + timedelta(days=delay))
    assert released.starts_on == starts_on


async def test_release_is_idempotent_and_accepts_typed_code() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    await scenario.create(ana)
    second = await scenario.create(ana)
    code = await scenario.repository.release_code(second.id)
    first_time = await scenario.manage.release(f"  {code.lower()} ", NOW)
    again = await scenario.manage.release(code, at_day(5))
    assert first_time is not None
    assert again == first_time
    assert await scenario.manage.release("ZZZZZZZZZ", NOW) is None


@pytest.mark.parametrize(("ahead", "accepted"), [(-1, False), (0, True), (30, True), (31, False)])
async def test_start_goes_from_today_to_thirty_days_ahead(ahead: int, accepted: bool) -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    result = await scenario.manage.create(
        ana, ZONE, Topic.STUDY, 7, FIRST + timedelta(days=ahead), NOW
    )
    if accepted:
        assert isinstance(result, Ok)
    else:
        assert isinstance(result, Err)
        assert result.erro.codigo == INVALID_START


@pytest.mark.parametrize("duration", [0, 6, 8, 22])
async def test_only_seven_or_twenty_one_days(duration: int) -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    result = await scenario.manage.create(ana, ZONE, Topic.STUDY, duration, FIRST, NOW)
    assert isinstance(result, Err)
    assert result.erro.codigo == INVALID_DURATION


async def test_removed_person_cannot_use_the_old_link() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    leo = await scenario.enter(challenge.id, "leo")
    old = await scenario.token(challenge.id)

    assert await scenario.manage.remove(ana, challenge.id, "leo", NOW)

    assert await scenario.nicknames(challenge.id) == ["ana"]
    assert await scenario.participation.join(leo, old, NOW) == (JoinStatus.NOT_FOUND, None)
    assert await scenario.participation.preview(old, NOW) is None
    assert await scenario.token(challenge.id) != old


async def test_rotated_link_refuses_the_old_one_and_accepts_the_new() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    old = await scenario.token(challenge.id)

    new = await scenario.manage.rotate_invite(ana, challenge.id)

    assert new is not None
    assert new != old
    leo = scenario.person("leo")
    assert await scenario.participation.join(leo, old, NOW) == (JoinStatus.NOT_FOUND, None)
    assert await scenario.participation.join(leo, new, NOW) == (JoinStatus.JOINED, challenge.id)


async def test_member_who_is_not_owner_cannot_conduct() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    leo = await scenario.enter(challenge.id, "leo")
    token = await scenario.token(challenge.id)

    assert await scenario.manage.invite(leo, challenge.id) is None
    assert await scenario.manage.rotate_invite(leo, challenge.id) is None
    assert not await scenario.manage.remove(leo, challenge.id, "ana", NOW)

    assert await scenario.nicknames(challenge.id) == ["ana", "leo"]
    assert await scenario.token(challenge.id) == token


@pytest.mark.parametrize("nickname", ["ana", "ninguem"])
async def test_owner_cannot_remove_self_or_unknown_nickname(nickname: str) -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    token = await scenario.token(challenge.id)
    assert not await scenario.manage.remove(ana, challenge.id, nickname, NOW)
    assert await scenario.nicknames(challenge.id) == ["ana"]
    assert await scenario.token(challenge.id) == token


async def test_owner_leaving_passes_to_who_joined_first() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    leo = await scenario.enter(challenge.id, "leo", now=NOW + timedelta(minutes=1))
    await scenario.enter(challenge.id, "bia", now=NOW + timedelta(minutes=2))

    assert await scenario.participation.leave(ana, challenge.id, NOW)

    assert (await scenario.stored(challenge.id)).owner_id == leo
    assert await scenario.manage.invite(ana, challenge.id) is None
    assert await scenario.manage.invite(leo, challenge.id) is not None


async def test_last_person_leaving_deletes_the_challenge() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    token = await scenario.token(challenge.id)

    assert await scenario.participation.leave(ana, challenge.id, NOW)

    assert await scenario.repository.get(challenge.id) is None
    assert await scenario.participation.preview(token, NOW) is None
    assert await scenario.view.mine(ana, NOW) == []


async def test_goal_follows_the_group_until_third_day_and_then_freezes() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    await scenario.create(ana)  # usa o grátis, de 4 vagas
    challenge = await scenario.release((await scenario.create(ana)).id)
    leo = await scenario.enter(challenge.id, "leo")
    for name in ("mia", "bia"):
        await scenario.enter(challenge.id, name)
    assert (await scenario.details(ana, challenge.id, at_day(3))).group_goal == 17
    await scenario.enter(challenge.id, "rui", now=at_day(3))
    assert (await scenario.details(ana, challenge.id, at_day(3))).group_goal == 21
    assert (await scenario.stored(challenge.id)).goal is None

    assert (await scenario.details(ana, challenge.id, at_day(4))).group_goal == 21
    await scenario.participation.leave(leo, challenge.id, at_day(5))

    assert (await scenario.stored(challenge.id)).goal == 21
    assert (await scenario.details(ana, challenge.id, at_day(5))).group_goal == 21


@pytest.mark.parametrize("by_owner", [False, True])
async def test_exit_after_third_day_freezes_goal_before_the_person_goes(by_owner: bool) -> None:
    """Sem acesso anterior, a meta ainda conta quem está saindo."""
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    leo = await scenario.enter(challenge.id, "leo")
    await scenario.enter(challenge.id, "rui")

    if by_owner:
        assert await scenario.manage.remove(ana, challenge.id, "leo", at_day(4))
    else:
        assert await scenario.participation.leave(leo, challenge.id, at_day(4))

    assert (await scenario.stored(challenge.id)).goal == 13


async def test_repeat_only_after_the_end_and_only_once() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    await scenario.enter(challenge.id, "leo")

    early = await scenario.manage.repeat(ana, challenge.id, date(2027, 1, 16), at_day(7))
    assert isinstance(early, Err)
    assert early.erro.codigo == NOT_FINISHED

    again = await scenario.manage.repeat(ana, challenge.id, date(2027, 1, 17), at_day(8))
    assert isinstance(again, Ok)
    assert (await scenario.stored(challenge.id)).next_id == again.valor.id
    assert await scenario.nicknames(again.valor.id) == ["ana"]

    twice = await scenario.manage.repeat(ana, challenge.id, date(2027, 1, 17), at_day(8))
    assert isinstance(twice, Err)
    assert twice.erro.codigo == ALREADY_REPEATED
