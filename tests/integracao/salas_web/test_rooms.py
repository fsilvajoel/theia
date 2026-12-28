"""Rotas das salas e do aviso de ponta a ponta."""

from datetime import datetime, timedelta
from uuid import uuid4

import pytest

from tehia.apps.worker.salas_avisos import send_room_notices
from tehia.modulos.salas.dominio.notice import unsubscribe_token
from tests.fakes.accounts import FakeEmail
from tests.integracao.web.support import BASE, NOW, TODAY, World, group

from .support import answer_room, enter_room, show_room

pytestmark = pytest.mark.integracao

NOT_FOUND = (404, {"code": "nao_encontrado"})


async def test_enter_and_view_the_same_session(rooms: World) -> None:
    made = await group(rooms, "ana", "leo", "rui")
    ana, leo, rui = made.members
    empty = (await show_room(ana, made.challenge_id)).json()
    assert (empty["running"], empty["room"], empty["pending"]) == (True, None, None)

    first = (await enter_room(ana, made.challenge_id)).json()["room"]
    assert datetime.fromisoformat(first["ends_at"]) == NOW + timedelta(minutes=25)
    rooms.advance(minutes=10)
    second = (await enter_room(leo, made.challenge_id)).json()["room"]
    assert (second["id"], second["ends_at"]) == (first["id"], first["ends_at"])
    again = (await enter_room(ana, made.challenge_id, "assunto")).json()["room"]
    assert [(p["nickname"], p["mode"]) for p in again["people"]] == [
        (ana.nickname, "assunto"),
        (leo.nickname, "neutro"),
    ]

    outside = (await show_room(rui, made.challenge_id)).json()["room"]
    assert outside["am_in"] is False
    assert [p["nickname"] for p in outside["people"]] == [ana.nickname, leo.nickname]

    query = "SELECT dados::text FROM eventos WHERE tipo = 'sala.entrou' AND usuario_id = :u"
    for person in (ana, leo):
        assert await rooms.column(query, u=person.user_id) == ["{}"]


async def test_leave_only_from_an_open_session_one_is_in(rooms: World) -> None:
    made = await group(rooms, "ana", "leo", "rui")
    ana, leo, rui = made.members
    session_id = (await enter_room(ana, made.challenge_id)).json()["room"]["id"]
    await enter_room(leo, made.challenge_id)
    path = f"/salas/{session_id}/sair"

    outside = await rui.post(path)
    assert (outside.status_code, outside.json()) == NOT_FOUND
    assert (await ana.post(path)).status_code == 204
    repeated = await ana.post(path)
    assert (repeated.status_code, repeated.json()) == NOT_FOUND
    people = (await show_room(leo, made.challenge_id)).json()["room"]["people"]
    assert [p["nickname"] for p in people] == [leo.nickname]
    assert await rooms.column(
        "SELECT tipo FROM eventos WHERE usuario_id = :u AND tipo LIKE 'sala.%'", u=ana.user_id
    ) == ["sala.entrou"]

    rooms.advance(minutes=25)
    ended = await leo.post(path)
    assert (ended.status_code, ended.json()) == NOT_FOUND


async def test_who_leaves_is_not_notified_until_the_next_day(rooms: World) -> None:
    made = await group(rooms, "ana", "leo")
    ana, leo = made.members
    assert (await ana.post("/avisos", {"on": True})).status_code == 204
    session_id = (await enter_room(leo, made.challenge_id)).json()["room"]["id"]
    await enter_room(ana, made.challenge_id)
    assert (await ana.post(f"/salas/{session_id}/sair")).status_code == 204

    async def notified() -> bool:
        mail = FakeEmail()
        await send_room_notices(rooms.engine, mail, "s" * 32, BASE, rooms.clock)
        return ana.email in [sent.to for sent in mail.sent]

    assert not await notified()
    rooms.advance(days=1)
    await enter_room(leo, made.challenge_id)
    assert await notified()


async def test_others_challenge_and_session_do_not_exist(rooms: World) -> None:
    made = await group(rooms, "ana")
    (ana,) = made.members
    session_id = (await enter_room(ana, made.challenge_id)).json()["room"]["id"]
    bia = await rooms.person("bia")
    for challenge_id, room_id in (
        (made.challenge_id, session_id),
        (str(uuid4()), str(uuid4())),
        ("abc", "abc"),
    ):
        answers = [
            await bia.get(f"/desafios/{challenge_id}/sala"),
            await bia.post(f"/desafios/{challenge_id}/sala/entrar"),
            await bia.post(f"/salas/{room_id}/sair"),
            await answer_room(bia, room_id, "fiz"),
        ]
        assert [(a.status_code, a.json()) for a in answers] == [NOT_FOUND] * 4


async def test_challenge_not_started(rooms: World) -> None:
    made = await group(rooms, "ana", starts_on=TODAY + timedelta(days=1))
    (ana,) = made.members
    view = (await show_room(ana, made.challenge_id)).json()
    assert (view["running"], view["room"]) == (False, None)
    refused = await ana.post(f"/desafios/{made.challenge_id}/sala/entrar")
    assert (refused.status_code, refused.json()) == (409, {"code": "desafio_fora_de_andamento"})


async def test_answer_window_and_active_day(rooms: World) -> None:
    made = await group(rooms, "ana", "leo")
    ana, leo = made.members
    session_id = (await enter_room(ana, made.challenge_id, "assunto")).json()["room"]["id"]
    await enter_room(leo, made.challenge_id)

    early = await answer_room(ana, session_id, "fiz")
    assert (early.status_code, early.json()) == (409, {"code": "sessao_em_andamento"})
    rooms.advance(minutes=25)
    saved = await answer_room(ana, session_id, "fiz")
    assert (saved.status_code, saved.json()) == (
        200,
        {"celebration": "short", "active_days": 1, "streak": 1, "mark_day": "2026-12-27"},
    )
    same = await answer_room(ana, session_id, "fiz")
    assert (same.status_code, same.json()["celebration"]) == (200, "none")
    other = await answer_room(ana, session_id, "travei")
    assert (other.status_code, other.json()) == (409, {"code": "ja_respondida"})
    marks = "SELECT count(*) FROM marcacoes WHERE usuario_id = :u"
    assert await rooms.column(marks, u=ana.user_id) == [0]

    rooms.advance(days=2)
    late = await answer_room(leo, session_id, "fiz")
    assert (late.status_code, late.json()) == (409, {"code": "prazo_encerrado"})


async def test_notice_switch_and_unsubscribe_link(rooms: World) -> None:
    ana = await rooms.person("ana")
    assert (await ana.get("/avisos")).json() == {"on": False}
    assert (await ana.post("/avisos", {"on": True})).status_code == 204
    assert (await ana.get("/avisos")).json() == {"on": True}

    visitor = rooms.client()
    token = unsubscribe_token("s" * 32, ana.user_id)
    forged = unsubscribe_token("t" * 32, ana.user_id)
    refused = await visitor.post("/api/avisos/desligar", json={"token": forged})
    assert (refused.status_code, refused.json()) == NOT_FOUND
    assert (await ana.get("/avisos")).json() == {"on": True}
    for _ in range(2):
        done = await visitor.post("/api/avisos/desligar", json={"token": token})
        assert done.status_code == 204
    assert (await ana.get("/avisos")).json() == {"on": False}
