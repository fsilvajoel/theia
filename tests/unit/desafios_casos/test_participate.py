"""Casos de uso de participar: entrar, marcar, reagir e o acesso de quem é de fora."""

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from tests.fakes.challenge_scenario import FIRST, NOW, ZONE, Scenario, at_day

from tehia.modulos.desafios.casos_de_uso.manage import NOT_FOUND
from tehia.modulos.desafios.casos_de_uso.participate import (
    InvitePreview,
    JoinStatus,
    MarkStatus,
)
from tehia.modulos.desafios.dominio.challenge import ChallengeId, Topic
from tehia.shared.resultado import Err

# 11/01 em São Paulo, 12/01 em Lisboa.
NEAR_MIDNIGHT = datetime(2027, 1, 12, 2, 30, tzinfo=UTC)
LISBON = "Europe/Lisbon"


async def test_preview_shows_only_the_public_summary() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    preview = await scenario.participation.preview(await scenario.token(challenge.id), NOW)
    assert preview == InvitePreview(Topic.STUDY, 7, FIRST, "ana")
    assert await scenario.participation.preview("token-invalido", NOW) is None


async def test_joining_twice_does_not_duplicate() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    leo = await scenario.enter(challenge.id, "leo")
    assert await scenario.join(leo, challenge.id) is JoinStatus.ALREADY_IN
    assert await scenario.nicknames(challenge.id) == ["ana", "leo"]


@pytest.mark.parametrize(("day", "status"), [(3, JoinStatus.JOINED), (4, JoinStatus.CLOSED)])
async def test_entry_closes_after_the_third_day(day: int, status: JoinStatus) -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    leo = scenario.person("leo")
    assert await scenario.join(leo, challenge.id, at_day(day)) is status


async def test_each_person_marks_in_own_timezone() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    rui = await scenario.enter(challenge.id, "rui", LISBON)
    mark = scenario.participation.mark
    eleventh, twelfth = date(2027, 1, 11), date(2027, 1, 12)

    assert await mark(ana, ZONE, challenge.id, twelfth, NEAR_MIDNIGHT) is MarkStatus.NOT_ALLOWED
    assert await mark(ana, ZONE, challenge.id, eleventh, NEAR_MIDNIGHT) is MarkStatus.DONE
    assert await mark(ana, ZONE, challenge.id, FIRST, NEAR_MIDNIGHT) is MarkStatus.DONE

    assert await mark(rui, LISBON, challenge.id, FIRST, NEAR_MIDNIGHT) is MarkStatus.NOT_ALLOWED
    assert await mark(rui, LISBON, challenge.id, twelfth, NEAR_MIDNIGHT) is MarkStatus.DONE
    assert await mark(rui, LISBON, challenge.id, twelfth, NEAR_MIDNIGHT) is MarkStatus.UNCHANGED

    assert (await scenario.details(ana, challenge.id, NEAR_MIDNIGHT)).points == 2
    assert (await scenario.details(rui, challenge.id, NEAR_MIDNIGHT)).points == 1


async def test_entry_day_is_the_one_of_the_person_timezone() -> None:
    """Quem entra em Lisboa já no dia 12 não marca o 11, mesmo que ainda seja 11 em casa."""
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    rui = await scenario.enter(challenge.id, "rui", LISBON, NEAR_MIDNIGHT)
    leo = await scenario.enter(challenge.id, "leo", ZONE, NEAR_MIDNIGHT)
    eleventh = date(2027, 1, 11)
    mark = scenario.participation.mark

    refused = await mark(rui, LISBON, challenge.id, eleventh, NEAR_MIDNIGHT)
    assert refused is MarkStatus.NOT_ALLOWED
    assert await mark(leo, ZONE, challenge.id, eleventh, NEAR_MIDNIGHT) is MarkStatus.DONE


async def test_unmark_follows_the_same_window() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    mark, unmark = scenario.participation.mark, scenario.participation.unmark
    assert await mark(ana, ZONE, challenge.id, FIRST, NOW) is MarkStatus.DONE

    assert await unmark(ana, ZONE, challenge.id, FIRST, at_day(3)) is MarkStatus.NOT_ALLOWED
    assert (await scenario.details(ana, challenge.id, at_day(3))).points == 1

    assert await unmark(ana, ZONE, challenge.id, FIRST, at_day(2)) is MarkStatus.DONE
    assert await unmark(ana, ZONE, challenge.id, FIRST, at_day(2)) is MarkStatus.UNCHANGED
    assert (await scenario.details(ana, challenge.id, at_day(2))).points == 0


async def test_clap_counts_once_per_person_and_only_inside_the_challenge() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    other = await scenario.create(ana)
    leo = await scenario.enter(challenge.id, "leo")
    await scenario.participation.mark(ana, ZONE, challenge.id, FIRST, NOW)
    (item,) = (await scenario.details(leo, challenge.id)).feed
    clap = scenario.participation.clap

    assert await clap(leo, challenge.id, item.id, True)
    assert await clap(leo, challenge.id, item.id, True)
    (clapped,) = (await scenario.details(leo, challenge.id)).feed
    assert (clapped.claps, clapped.clapped_by_me) == (1, True)

    assert not await clap(ana, other.id, item.id, True)
    assert await clap(leo, challenge.id, item.id, False)
    (cleared,) = (await scenario.details(leo, challenge.id)).feed
    assert (cleared.claps, cleared.clapped_by_me) == (0, False)


@pytest.mark.parametrize("existing", [True, False])
async def test_outsider_gets_nothing_from_any_method(existing: bool) -> None:
    """Desafio alheio e desafio inexistente respondem igual, e nada muda."""
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    await scenario.enter(challenge.id, "leo")
    await scenario.participation.mark(ana, ZONE, challenge.id, FIRST, NOW)
    (item,) = (await scenario.details(ana, challenge.id)).feed
    token = await scenario.token(challenge.id)
    outsider = scenario.person("rui")
    target = challenge.id if existing else ChallengeId(uuid4())
    part, manage = scenario.participation, scenario.manage
    later = at_day(8)

    assert await scenario.view.details(outsider, target, NOW) is None
    assert await scenario.view.mine(outsider, NOW) == []
    assert not await part.leave(outsider, target, NOW)
    assert await part.mark(outsider, ZONE, target, FIRST, NOW) is MarkStatus.NOT_FOUND
    assert await part.unmark(outsider, ZONE, target, FIRST, NOW) is MarkStatus.NOT_FOUND
    assert not await part.clap(outsider, target, item.id, True)
    assert await part.join_next(outsider, target, later) == (JoinStatus.NOT_FOUND, None)
    assert await manage.invite(outsider, target) is None
    assert await manage.rotate_invite(outsider, target) is None
    assert not await manage.remove(outsider, target, "leo", NOW)
    repeated = await manage.repeat(outsider, target, later.date() + timedelta(days=1), later)
    assert isinstance(repeated, Err)
    assert repeated.erro.codigo == NOT_FOUND

    assert await scenario.nicknames(challenge.id) == ["ana", "leo"]
    assert await scenario.token(challenge.id) == token
    assert (await scenario.details(ana, challenge.id)).feed == [item]
