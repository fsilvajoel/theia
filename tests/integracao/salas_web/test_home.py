"""``GET /desafios`` da tela "Juntos": só o que a tela do desafio já mostra a quem participa."""

from datetime import UTC, datetime
from typing import TypedDict, cast

import pytest

from tests.integracao.web.support import Person, World, group, web_settings

from .support import answer_room, enter_room

pytestmark = pytest.mark.integracao

SECRET = "MARCADOR-SECRETO-4412"  # noqa: S105
# 14:07 em São Paulo.
TASK_TIME = datetime(2026, 12, 27, 17, 7, tzinfo=UTC)


class FocusingPerson(TypedDict):
    nickname: str
    mode: str
    is_me: bool


class HomeCard(TypedDict):
    focusing: list[FocusingPerson]
    group_goal: int | None
    group_total: int | None
    marked_today: bool
    points: int
    room: object
    today: str


async def home(person: Person) -> list["HomeCard"]:
    response = await person.get("/desafios")
    assert response.status_code == 200, response.text
    return cast("list[HomeCard]", response.json())


async def test_card_brings_group_points_and_who_is_focusing(rooms: World) -> None:
    made = await group(rooms, "ana", "leo", "rui", "bia")
    ana, leo, *_ = made.members
    eva = await rooms.person("eva")
    (before,) = await home(leo)
    assert (before["group_total"], before["group_goal"], before["points"]) == (0, 17, 0)
    assert before["focusing"] == []

    await enter_room(ana, made.challenge_id)
    (during,) = await home(leo)
    assert during["focusing"] == [{"nickname": ana.nickname, "mode": "neutro", "is_me": False}]
    assert (await home(ana))[0]["focusing"][0]["is_me"] is True
    assert await home(eva) == []

    assert (
        await leo.post(f"/desafios/{made.challenge_id}/marcar", {"day": before["today"]})
    ).is_success
    (marked,) = await home(leo)
    assert (marked["points"], marked["group_total"], marked["marked_today"]) == (1, 1, True)


async def test_private_task_and_session_answer_never_show_today(rooms: World) -> None:
    made = await group(rooms, "ana", "leo", "rui", "bia")
    ana, leo, *_ = made.members
    rooms.clock.definir(TASK_TIME)
    task_id = await ana.create_task(SECRET)
    assert (await ana.done(task_id)).status_code == 200
    session_id = (await enter_room(ana, made.challenge_id)).json()["room"]["id"]
    rooms.advance(minutes=25)
    assert (await answer_room(ana, session_id, "travei")).status_code == 200

    response = await leo.get("/desafios")

    (card,) = response.json()
    assert (card["group_total"], card["focusing"]) == (0, [])
    for value in (SECRET, "14:07", "travei", ana.email, str(ana.user_id)):
        assert value not in response.text, value
    detail = (await leo.get(f"/desafios/{made.challenge_id}")).json()
    rooms.advance(days=1)
    (tomorrow,) = await home(leo)
    assert (detail["group_total"], tomorrow["group_total"]) == (0, 1)


async def test_total_is_null_below_four_and_focusing_null_with_rooms_off(rooms: World) -> None:
    made = await group(rooms, "ana", "leo", "rui")
    ana, leo, _ = made.members
    await enter_room(ana, made.challenge_id)
    (card,) = await home(leo)
    assert (card["group_total"], card["group_goal"]) == (None, None)

    off = rooms.client(web_settings(SALAS_ATIVAS=False))
    await rooms.sign_in(leo.email, off)
    (hidden,) = (await off.get("/api/desafios")).json()

    assert hidden["focusing"] is None
    assert ana.nickname not in str(hidden["focusing"])
