"""Turma: o grupo continua de um desafio para o outro, com ranking em dias."""

from datetime import timedelta

from tests.fakes.challenge_scenario import FIRST, ZONE, Scenario, at_day

from tehia.modulos.desafios.dominio.challenge import ChallengeId
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok

# A rodada seguinte começa 10 dias depois; ``at_day`` conta a partir da primeira.
_SECOND = FIRST + timedelta(days=10)
_LATER = at_day(11)


async def _two_rounds(scenario: Scenario) -> tuple[ChallengeId, ChallengeId, UsuarioId, UsuarioId]:
    ana = scenario.person("ana")
    first = await scenario.create(ana)
    leo = await scenario.enter(first.id, "leo")
    for user in (ana, leo):
        await scenario.participation.mark(user, ZONE, first.id, FIRST, at_day(1))
    await scenario.participation.mark(leo, ZONE, first.id, FIRST + timedelta(1), at_day(2))
    repeated = await scenario.manage.repeat(ana, first.id, _SECOND, at_day(9))
    assert isinstance(repeated, Ok)
    second = repeated.valor
    # O segundo desafio de Ana não é o gratuito: precisa de liberação.
    await scenario.manage.release(await scenario.repository.release_code(second.id), at_day(9))
    return first.id, second.id, ana, leo


async def test_first_round_has_no_turma_yet() -> None:
    scenario = Scenario()
    ana = scenario.person("ana")
    challenge = await scenario.create(ana)
    assert (await scenario.details(ana, challenge.id)).turma is None


async def test_turma_adds_the_days_of_every_round() -> None:
    scenario = Scenario()
    first, second, ana, leo = await _two_rounds(scenario)
    await scenario.participation.join_next(leo, first, at_day(9))
    await scenario.participation.mark(ana, ZONE, second, _SECOND, _LATER)

    turma = (await scenario.details(ana, second, _LATER)).turma

    assert turma is not None
    assert turma.rounds == 2
    assert [(row.nickname, row.points, row.position) for row in turma.board] == [
        ("ana", 2, 1),
        ("leo", 2, 1),
    ]


async def test_who_is_not_in_this_round_never_appears() -> None:
    scenario = Scenario()
    _, second, ana, _ = await _two_rounds(scenario)

    turma = (await scenario.details(ana, second, _LATER)).turma

    assert turma is not None
    assert [row.nickname for row in turma.board] == ["ana"]
