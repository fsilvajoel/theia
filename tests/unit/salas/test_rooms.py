"""Ver, entrar, sair e responder."""

from datetime import date, datetime, timedelta
from uuid import uuid4

import pytest
from tests.unit.salas.scenario import DAY, FIRST, ZONE, Scenario, at

from tehia.modulos.desafios.casos_de_uso.view import ViewChallenges
from tehia.modulos.salas.casos_de_uso.rooms import AnswerStatus, EnterStatus, RoomView
from tehia.modulos.salas.dominio.room import Answer, Mode, RoomId
from tehia.shared.assuntos import Topic
from tehia.shared.ids import UsuarioId

LAST = date(2027, 1, 2)
NEXT = date(2026, 12, 29)


@pytest.fixture
async def scenario() -> Scenario:
    scenario = Scenario()
    await scenario.setup()
    return scenario


def names(view: RoomView) -> list[str]:
    assert view.room is not None
    return [person.nickname for person in view.room.people]


async def test_one_session_per_challenge_and_everyone_ends_together(scenario: Scenario) -> None:
    status, first = await scenario.enter(scenario.ana, at(10))
    assert status is EnterStatus.ENTERED
    assert first.room is not None
    assert (first.room.ends_at, first.room.am_in, names(first)) == (at(10, 25), True, ["Ana"])
    assert (first.topic, first.running, first.server_now) == (Topic.READING, True, at(10))

    status, second = await scenario.enter(scenario.leo, at(10, 10))
    assert status is EnterStatus.ENTERED
    assert second.room is not None
    assert (second.room.id, second.room.ends_at) == (first.room.id, at(10, 25))
    assert names(second) == ["Ana", "Léo"]
    assert [p.is_me for p in second.room.people] == [False, True]


async def test_entering_again_only_changes_the_mode(scenario: Scenario) -> None:
    await scenario.enter(scenario.ana, at(10))
    await scenario.enter(scenario.leo, at(10, 10))
    status, view = await scenario.enter(scenario.ana, at(10, 11), Mode.TOPIC)
    assert status is EnterStatus.ALREADY_IN
    assert view.room is not None
    assert [(p.nickname, p.mode) for p in view.room.people] == [
        ("Ana", Mode.TOPIC),
        ("Léo", Mode.NEUTRAL),
    ]


async def test_a_finished_session_gives_place_to_a_new_one(scenario: Scenario) -> None:
    first = await scenario.open(scenario.ana, at(10))
    status, view = await scenario.enter(scenario.rui, at(10, 25))
    assert status is EnterStatus.ENTERED
    assert view.room is not None
    assert view.room.id != first
    assert (view.room.ends_at, names(view)) == (at(10, 50), ["Rui"])


async def test_stranger_and_unknown_challenge_look_the_same(scenario: Scenario) -> None:
    stranger = scenario.person("Eva")
    for user_id, challenge_id in ((stranger, scenario.challenge_id), (scenario.ana, uuid4())):
        assert await scenario.service.view(user_id, ZONE, challenge_id, at(10)) is None
        result = await scenario.service.enter(user_id, ZONE, challenge_id, Mode.NEUTRAL, at(10))
        assert result == (EnterStatus.NOT_FOUND, None)
    assert not scenario.repository.rooms


@pytest.mark.parametrize("now", [at(10, day=date(2027, 1, 3)), at(10, day=date(2026, 12, 26))])
async def test_challenge_out_of_period(scenario: Scenario, now: datetime) -> None:
    result = await scenario.service.enter(
        scenario.ana, ZONE, scenario.challenge_id, Mode.NEUTRAL, now
    )
    assert result == (EnterStatus.NOT_RUNNING, None)
    view = await scenario.view(scenario.ana, now)
    assert (view.running, view.room) == (False, None)


async def test_session_over_the_last_day_is_seen_only_by_who_is_in(scenario: Scenario) -> None:
    await scenario.enter(scenario.ana, at(23, 50, day=LAST))
    after = at(0, 5, day=date(2027, 1, 3))
    ana = await scenario.view(scenario.ana, after)
    assert (ana.running, names(ana)) == (False, ["Ana"])
    assert (await scenario.view(scenario.leo, after)).room is None


@pytest.mark.parametrize(
    ("now", "status"),
    [
        (at(10, 24), AnswerStatus.TOO_EARLY),
        (at(10, 25), AnswerStatus.SAVED),
        (at(23, 59, day=NEXT), AnswerStatus.SAVED),
        (at(0, day=date(2026, 12, 30)), AnswerStatus.TOO_LATE),
    ],
)
async def test_answer_window(scenario: Scenario, now: datetime, status: AnswerStatus) -> None:
    session = await scenario.open(scenario.ana, at(10))
    assert (await scenario.answer(scenario.ana, session, Answer.DONE, now)).status is status
    saved = status is AnswerStatus.SAVED
    assert scenario.challenges.kept_days.get(scenario.ana, set()) == ({DAY} if saved else set())


async def test_answers_once(scenario: Scenario) -> None:
    session = await scenario.open(scenario.ana, at(10))
    statuses = [
        (await scenario.answer(scenario.ana, session, answer, at(10, 30))).status
        for answer in (Answer.DONE, Answer.DONE, Answer.STUCK)
    ]
    assert statuses == [AnswerStatus.SAVED, AnswerStatus.UNCHANGED, AnswerStatus.ALREADY_ANSWERED]
    attended = await scenario.repository.attended(session, scenario.ana)
    assert attended is not None
    assert attended.answer is Answer.DONE


@pytest.mark.parametrize("answer", list(Answer))
async def test_only_done_keeps_the_day_and_nothing_marks(
    scenario: Scenario, answer: Answer
) -> None:
    session = await scenario.open(scenario.ana, at(10), Mode.TOPIC)
    await scenario.answer(scenario.ana, session, answer, at(10, 25))
    expected = {DAY} if answer is Answer.DONE else set()
    assert scenario.challenges.kept_days.get(scenario.ana, set()) == expected
    assert not scenario.challenges.marks


async def test_late_session_keeps_the_start_day(scenario: Scenario) -> None:
    session = await scenario.open(scenario.ana, at(23, 50))
    result = await scenario.answer(scenario.ana, session, Answer.DONE, at(0, 20, day=NEXT))
    assert result.status is AnswerStatus.SAVED
    assert scenario.challenges.kept_days[scenario.ana] == {DAY}


async def test_deadline_of_a_session_that_crosses_midnight(scenario: Scenario) -> None:
    session = await scenario.open(scenario.ana, at(23, 50))
    last = at(23, 59, day=date(2026, 12, 30))
    pending = (await scenario.view(scenario.ana, last)).pending
    assert pending is not None
    assert pending.answer_until == at(0, day=date(2026, 12, 31))
    result = await scenario.answer(scenario.ana, session, Answer.STUCK, last)
    assert result.status is AnswerStatus.SAVED


@pytest.mark.parametrize(("mode", "expected"), [(Mode.TOPIC, DAY), (Mode.NEUTRAL, None)])
async def test_mark_day_is_offered_after_a_topic_session(
    scenario: Scenario, mode: Mode, expected: date | None
) -> None:
    session = await scenario.open(scenario.ana, at(10), mode)
    result = await scenario.answer(scenario.ana, session, Answer.PROGRESS, at(10, 25))
    assert result.mark_day == expected
    again = await scenario.answer(scenario.ana, session, Answer.PROGRESS, at(10, 26))
    assert (again.status, again.mark_day) == (AnswerStatus.UNCHANGED, expected)


async def test_mark_day_is_not_offered_for_a_marked_day(scenario: Scenario) -> None:
    session = await scenario.open(scenario.ana, at(10), Mode.TOPIC)
    await scenario.participation.mark(scenario.ana, ZONE, scenario.challenge_id, DAY, at(10, 20))
    result = await scenario.answer(scenario.ana, session, Answer.DONE, at(10, 25))
    assert result.mark_day is None


async def test_mark_day_only_for_today_or_yesterday(scenario: Scenario) -> None:
    session = await scenario.open(scenario.ana, at(23, 50))
    await scenario.enter(scenario.ana, at(23, 51), Mode.TOPIC)
    result = await scenario.answer(
        scenario.ana, session, Answer.DONE, at(1, day=date(2026, 12, 30))
    )
    assert (result.status, result.mark_day) == (AnswerStatus.SAVED, None)


async def test_mark_day_stays_inside_the_period_in_the_person_timezone(
    scenario: Scenario,
) -> None:
    # 23:00 de 02/01 em São Paulo já é 03/01 em Lisboa: fora do desafio.
    session = await scenario.open(scenario.ana, at(23, day=LAST), Mode.TOPIC)
    result = await scenario.service.answer(
        scenario.ana, "Europe/Lisbon", session, Answer.DONE, at(23, 30, day=LAST)
    )
    assert (result.status, result.mark_day) == (AnswerStatus.SAVED, None)


async def test_who_was_not_there_cannot_answer_or_see_the_question(scenario: Scenario) -> None:
    session = await scenario.open(scenario.ana, at(10))
    for target in (session, RoomId(uuid4())):
        result = await scenario.answer(scenario.leo, target, Answer.DONE, at(10, 25))
        assert result.status is AnswerStatus.NOT_FOUND
    assert (await scenario.view(scenario.leo, at(10, 25))).pending is None
    assert not scenario.challenges.kept_days


async def test_leaving_the_challenge_ends_the_presence(scenario: Scenario) -> None:
    await scenario.enter(scenario.ana, at(10))
    session = await scenario.open(scenario.leo, at(10, 1))
    await scenario.participation.leave(scenario.leo, scenario.challenge_id, at(10, 5))
    assert names(await scenario.view(scenario.ana, at(10, 6))) == ["Ana"]
    result = await scenario.answer(scenario.leo, session, Answer.DONE, at(10, 25))
    assert result.status is AnswerStatus.NOT_FOUND

    await scenario.rejoin(scenario.leo, at(10, 30, day=FIRST + timedelta(days=1)))
    assert names(await scenario.view(scenario.ana, at(10, 6))) == ["Ana"]
    assert (await scenario.view(scenario.leo, at(10, 25))).pending is None


async def test_session_emptied_by_leaving_the_challenge_is_not_shown(scenario: Scenario) -> None:
    await scenario.enter(scenario.leo, at(10))
    await scenario.participation.leave(scenario.leo, scenario.challenge_id, at(10, 5))
    assert (await scenario.view(scenario.ana, at(10, 6))).room is None


async def test_leave_during_the_session(scenario: Scenario) -> None:
    session = await scenario.open(scenario.ana, at(10))
    await scenario.enter(scenario.leo, at(10, 1))
    scenario.repository.locks.clear()
    assert await scenario.service.leave(scenario.ana, session, at(10, 10)) is True
    assert scenario.repository.locks == ["pessoa", "desafio"]
    view = await scenario.view(scenario.leo, at(10, 11))
    assert names(view) == ["Léo"]
    assert (await scenario.view(scenario.ana, at(10, 25))).pending is None
    assert await scenario.service.leave(scenario.ana, session, at(10, 12)) is False
    assert await scenario.service.leave(scenario.rui, session, at(10, 12)) is False
    assert await scenario.service.leave(scenario.leo, session, at(10, 25)) is False
    assert (await scenario.view(scenario.leo, at(10, 25))).pending is not None


async def test_who_left_can_come_back(scenario: Scenario) -> None:
    session = await scenario.open(scenario.ana, at(10))
    await scenario.enter(scenario.leo, at(10, 1))
    await scenario.service.leave(scenario.ana, session, at(10, 10))
    status, view = await scenario.enter(scenario.ana, at(10, 11))
    assert status is EnterStatus.ENTERED
    assert names(view) == ["Léo", "Ana"]


async def test_empty_session_disappears(scenario: Scenario) -> None:
    session = await scenario.open(scenario.ana, at(10))
    assert await scenario.service.leave(scenario.ana, session, at(10, 10)) is True
    assert (await scenario.view(scenario.leo, at(10, 11))).room is None
    _, view = await scenario.enter(scenario.rui, at(10, 12))
    assert view.room is not None
    assert view.room.ends_at == at(10, 37)


async def test_enter_and_answer_lock_person_then_challenge(scenario: Scenario) -> None:
    session = await scenario.open(scenario.ana, at(10))
    assert scenario.repository.locks == ["pessoa", "desafio"]
    scenario.repository.locks.clear()
    await scenario.answer(scenario.ana, session, Answer.DONE, at(10, 25))
    assert scenario.repository.locks == ["pessoa", "desafio"]


async def test_pending_shows_only_to_who_was_there_until_answered(scenario: Scenario) -> None:
    session = await scenario.open(scenario.ana, at(10), Mode.TOPIC)
    assert (await scenario.view(scenario.ana, at(10, 24))).pending is None
    pending = (await scenario.view(scenario.ana, at(10, 25))).pending
    assert pending is not None
    assert (pending.session_id, pending.ended_at, pending.mode, pending.answer_until) == (
        session,
        at(10, 25),
        Mode.TOPIC,
        at(0, day=date(2026, 12, 30)),
    )
    assert (await scenario.view(scenario.leo, at(10, 25))).pending is None
    assert (await scenario.view(scenario.ana, at(0, day=date(2026, 12, 30)))).pending is None
    await scenario.answer(scenario.ana, session, Answer.STUCK, at(10, 26))
    assert (await scenario.view(scenario.ana, at(10, 27))).pending is None


async def test_pending_is_the_most_recent_unanswered(scenario: Scenario) -> None:
    older = await scenario.open(scenario.ana, at(10))
    newer = await scenario.open(scenario.ana, at(11))
    pending = (await scenario.view(scenario.ana, at(12))).pending
    assert pending is not None
    assert pending.session_id == newer
    await scenario.answer(scenario.ana, newer, Answer.DONE, at(12))
    pending = (await scenario.view(scenario.ana, at(12))).pending
    assert pending is not None
    assert pending.session_id == older


async def test_done_reaches_the_group_total_only_the_next_day(scenario: Scenario) -> None:
    await scenario.join("Bia")
    challenges = ViewChallenges(scenario.challenges, scenario.active)

    async def total(user_id: UsuarioId, now: datetime) -> int | None:
        view = await challenges.details(user_id, scenario.challenge_id, now)
        assert view is not None
        return view.group_total

    session = await scenario.open(scenario.ana, at(10))
    before = await total(scenario.leo, at(10, 24))
    assert before == 0
    await scenario.answer(scenario.ana, session, Answer.DONE, at(10, 25))
    assert await total(scenario.leo, at(23, 59)) == 0
    assert await total(scenario.leo, at(0, day=NEXT)) == 1


async def test_live_shows_the_session_only_to_participants(scenario: Scenario) -> None:
    await scenario.enter(scenario.ana, at(10))

    live = await scenario.service.live(scenario.leo, scenario.challenge_id, at(10, 1))
    assert live is not None
    assert ([p.nickname for p in live.people], live.am_in) == (["Ana"], False)
    mine = await scenario.service.live(scenario.ana, scenario.challenge_id, at(10, 1))
    assert mine is not None
    assert mine.am_in
    stranger = scenario.person("Eva")
    assert await scenario.service.live(stranger, scenario.challenge_id, at(10, 1)) is None
    assert await scenario.service.live(scenario.leo, scenario.challenge_id, at(10, 25)) is None
