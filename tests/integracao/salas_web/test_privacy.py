"""O grupo vê quem está na sessão; nunca a tarefa, o horário dela ou a resposta."""

from datetime import UTC, datetime

import pytest

from tests.integracao.web.support import World, group

from .support import answer_room, enter_room, show_room

pytestmark = pytest.mark.integracao

SECRET = "MARCADOR-SECRETO-7731"  # noqa: S105
# 14:07 em São Paulo.
TASK_TIME = datetime(2026, 12, 27, 17, 7, tzinfo=UTC)


@pytest.mark.parametrize("answer", ["fiz", "avancei", "travei"])
async def test_group_never_learns_task_or_answer(rooms: World, answer: str) -> None:
    made = await group(rooms, "ana", "leo")
    ana, leo = made.members
    rooms.clock.definir(TASK_TIME)
    task_id = await ana.create_task(SECRET)
    await rooms.execute("UPDATE tarefas SET quando = :at WHERE id = :id", at=TASK_TIME, id=task_id)
    assert (await ana.done(task_id)).status_code == 200
    assert SECRET in (await ana.get("/tarefas")).text

    session_id = (await enter_room(ana, made.challenge_id)).json()["room"]["id"]
    await enter_room(leo, made.challenge_id)
    during = [
        await show_room(leo, made.challenge_id),
        await leo.get(f"/desafios/{made.challenge_id}"),
    ]
    rooms.advance(minutes=25)
    assert (await answer_room(ana, session_id, answer)).status_code == 200
    seen = [
        *during,
        await show_room(leo, made.challenge_id),
        await leo.get(f"/desafios/{made.challenge_id}"),
        await enter_room(leo, made.challenge_id),
    ]

    hidden = (
        SECRET,
        "14:07",
        "travei",
        "avancei",
        "fiz",
        ana.email,
        leo.email,
        str(ana.user_id),
        str(leo.user_id),
    )
    for response in seen:
        assert response.status_code == 200, response.text
        for value in hidden:
            assert value not in response.text, (value, response.url)


async def test_pending_is_only_of_who_was_there(rooms: World) -> None:
    made = await group(rooms, "ana", "leo", "rui")
    ana, leo, rui = made.members
    session_id = (await enter_room(ana, made.challenge_id)).json()["room"]["id"]
    people = (await show_room(leo, made.challenge_id)).json()["room"]["people"]
    assert [p["nickname"] for p in people] == [ana.nickname]
    assert rui.nickname not in str(people)

    rooms.advance(minutes=25)
    pending = (await show_room(ana, made.challenge_id)).json()["pending"]
    assert pending["session_id"] == session_id
    assert (await show_room(leo, made.challenge_id)).json()["pending"] is None
    later = (await enter_room(rui, made.challenge_id)).json()
    assert [p["nickname"] for p in later["room"]["people"]] == [rui.nickname]
    assert later["pending"] is None


async def test_group_total_only_moves_on_the_next_day(rooms: World) -> None:
    # Com menos de 4 participantes o total nem aparece.
    made = await group(rooms, "ana", "leo", "rui", "bia")
    ana, *others = made.members

    async def totals() -> list[int]:
        found = [await p.get(f"/desafios/{made.challenge_id}") for p in others]
        return [response.json()["group_total"] for response in found]

    session_id = (await enter_room(ana, made.challenge_id)).json()["room"]["id"]
    before = await totals()
    rooms.advance(minutes=25)
    assert (await answer_room(ana, session_id, "fiz")).status_code == 200

    assert await totals() == before
    rooms.advance(days=1)
    assert await totals() == [total + 1 for total in before]
