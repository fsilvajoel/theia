"""Lista e detalhe: o que cada participante vê."""

from datetime import UTC, date, datetime, timedelta

from tests.fakes.challenge_scenario import FIRST, NOW, ZONE, Scenario, at_day

from tehia.modulos.desafios.dominio.challenge import Phase


async def test_mine_lists_only_own_challenges_latest_start_first() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    early = await scenario.create(ana)
    late = await scenario.create(ana, FIRST + timedelta(days=5))
    leo = await scenario.enter(early.id, "leo")

    assert [card.id for card in await scenario.view.mine(ana, NOW)] == [late.id, early.id]
    assert [card.id for card in await scenario.view.mine(leo, NOW)] == [early.id]


async def test_card_counts_days_and_shows_if_marked_today() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana, FIRST + timedelta(days=1))
    before = (await scenario.details(ana, challenge.id)).card
    assert (before.day, before.phase, before.marked_today) == (0, Phase.UPCOMING, False)

    second = FIRST + timedelta(days=1)
    await scenario.participation.mark(ana, ZONE, challenge.id, second, at_day(2))
    first_day = (await scenario.details(ana, challenge.id, at_day(2))).card
    assert (first_day.day, first_day.marked_today, first_day.today) == (1, True, second)
    after = (await scenario.details(ana, challenge.id, at_day(30))).card
    assert (after.day, after.phase, after.marked_today) == (7, Phase.FINISHED, False)


async def test_yesterday_can_be_marked_once_in_the_reader_timezone() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    rui = await scenario.enter(challenge.id, "rui", "Europe/Lisbon")
    # 10/01 em São Paulo, 11/01 em Lisboa.
    night = datetime(2027, 1, 11, 2, 30, tzinfo=UTC)

    assert not (await scenario.details(ana, challenge.id, night)).can_mark_yesterday
    lisbon = await scenario.details(rui, challenge.id, night)
    assert lisbon.can_mark_yesterday
    assert lisbon.today == date(2027, 1, 11)

    await scenario.participation.mark(rui, "Europe/Lisbon", challenge.id, FIRST, night)
    assert not (await scenario.details(rui, challenge.id, night)).can_mark_yesterday


async def test_total_is_hidden_with_three_and_private_today_waits() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    leo = await scenario.enter(challenge.id, "leo")
    await scenario.enter(challenge.id, "rui")
    scenario.active.add(leo, FIRST)
    hidden = await scenario.details(ana, challenge.id, at_day(2))
    assert (hidden.group_total, hidden.group_goal) == (None, None)

    await scenario.enter(challenge.id, "bia")

    shown = await scenario.details(ana, challenge.id)
    assert (shown.group_total, shown.group_goal) == (0, 17)
    tomorrow = await scenario.details(ana, challenge.id, at_day(2))
    assert tomorrow.group_total == 1
    assert [(row.is_me, row.points) for row in tomorrow.board] == [(True, 0)]
    assert tomorrow.feed == []


async def test_members_list_is_only_for_the_owner() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    leo = await scenario.enter(challenge.id, "leo", now=NOW + timedelta(minutes=1))

    owner = await scenario.details(ana, challenge.id)
    guest = await scenario.details(leo, challenge.id)

    assert (owner.is_owner, owner.member_nicknames) == (True, ["ana", "leo"])
    assert (guest.is_owner, guest.member_nicknames) == (False, [])
    assert guest.card.owner_nickname == "ana"


async def test_release_code_is_only_for_owner_while_pending() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    free = await scenario.create(ana)
    pending = await scenario.create(ana)
    code = await scenario.repository.release_code(pending.id)

    assert (await scenario.details(ana, free.id)).release_code is None
    assert (await scenario.details(ana, pending.id)).release_code == code

    await scenario.release(pending.id)
    leo = await scenario.enter(pending.id, "leo")
    released = await scenario.details(ana, pending.id)
    assert (released.release_code, released.capacity) == (None, 10)
    assert (await scenario.details(leo, pending.id)).release_code is None
