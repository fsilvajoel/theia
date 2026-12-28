"""Cartões da tela "Juntos": o mesmo total do placar, sem nada de quem não participa."""

from datetime import timedelta

from tests.fakes.challenge_scenario import FIRST, NOW, ZONE, Scenario, at_day


async def test_home_total_follows_the_board_rule() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    leo = await scenario.enter(challenge.id, "leo")
    await scenario.enter(challenge.id, "rui")
    scenario.active.add(leo, FIRST)

    (hidden,) = await scenario.view.home(ana, at_day(2))
    assert (hidden.group_total, hidden.group_goal) == (None, None)

    await scenario.enter(challenge.id, "bia")

    for now in (NOW, at_day(2), at_day(5)):
        (card,) = await scenario.view.home(ana, now)
        shown = await scenario.details(ana, challenge.id, now)
        assert (card.group_total, card.group_goal) == (shown.group_total, shown.group_goal)
    (today,) = await scenario.view.home(ana, NOW)
    (tomorrow,) = await scenario.view.home(ana, at_day(2))
    assert (today.group_total, tomorrow.group_total) == (0, 1)


async def test_home_shows_only_my_points_and_counts_my_mark_at_once() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    leo = await scenario.enter(challenge.id, "leo")
    for name in ("rui", "bia"):
        await scenario.enter(challenge.id, name)
    await scenario.participation.mark(leo, ZONE, challenge.id, FIRST, NOW)
    scenario.active.add(ana, FIRST)

    (mine,) = await scenario.view.home(ana, NOW)
    (theirs,) = await scenario.view.home(leo, NOW)

    assert (mine.points, mine.marked_today, mine.group_total) == (0, False, 1)
    assert (theirs.points, theirs.marked_today, theirs.group_total) == (1, True, 1)


async def test_home_is_empty_for_who_does_not_participate() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    await scenario.create(ana)

    assert await scenario.view.home(scenario.person("eva"), NOW) == []


async def test_home_keeps_order_and_days_of_each_period_apart() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    early = await scenario.create(ana)
    late = await scenario.create(ana, FIRST + timedelta(days=10))
    await scenario.release(late.id)
    for challenge in (early, late):
        for name in ("leo", "rui", "bia"):
            await scenario.enter(challenge.id, f"{name}-{challenge.starts_on.day}")
    scenario.active.add(ana, FIRST)

    cards = await scenario.view.home(ana, at_day(12))

    assert [(card.id, card.group_total) for card in cards] == [(late.id, 0), (early.id, 1)]
